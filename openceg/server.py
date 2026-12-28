"""Local web interface. No external scripts, analytics, write-to-disk or account requirements."""
import argparse, base64, json, threading, datetime as dt, tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from .core import check_company, gleif_search, validate_tax
from .documents import import_pdf, MAX_PDF
from . import portfolio, cordis, registry_index

VERSION="0.4.0"
STATIC=Path(__file__).parent/"static"
REFRESH_LOCK=threading.Lock()
REFRESH_STATE={"status":"idle"}
def refresh_worker():
    try:
        cordis.refresh()
        REFRESH_STATE.update(status="complete",finished_at=dt.datetime.now(dt.timezone.utc).isoformat(),message="A CORDIS helyi index frissült.")
    except Exception:
        REFRESH_STATE.update(status="failed",finished_at=dt.datetime.now(dt.timezone.utc).isoformat(),message="Az EU adatforrás most nem frissíthető. A korábbi helyi index megmarad.")
    finally:REFRESH_LOCK.release()

SLOTS=threading.BoundedSemaphore(2)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,fmt,*args): pass
    def respond(self,status,data,ctype="application/json; charset=utf-8"):
        if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status); self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        self.end_headers(); self.wfile.write(data)
    def valid_host(self):
        host=self.headers.get("Host","")
        return host in {f"localhost:{self.server.server_port}",f"127.0.0.1:{self.server.server_port}"}
    def do_GET(self):
        if not self.valid_host(): return self.respond(403,{"error":"Helyi hozzáférés szükséges."})
        p=urlparse(self.path)
        if p.path in ("/","/app.js","/style.css"):
            files={"/":("index.html","text/html"),"/app.js":("app.js","text/javascript"),"/style.css":("style.css","text/css")}
            f,ctype=files[p.path]; return self.respond(200,(STATIC/f).read_bytes(),ctype+"; charset=utf-8")
        if p.path=="/health": return self.respond(200,{"ok":True,"version":VERSION})
        if p.path=="/api/registry":
            try:return self.respond(200,registry_index.search(parse_qs(p.query).get("q",[""])[0]))
            except Exception:return self.respond(500,{"error":"A helyi cégindex nem olvasható."})
        if p.path=="/api/portfolio":
            try:return self.respond(200,{"snapshots":portfolio.list_snapshots()})
            except Exception:return self.respond(500,{"error":"A helyi mentések nem olvashatók."})
        if p.path=="/api/snapshot":
            try:return self.respond(200,portfolio.load(parse_qs(p.query).get("id",[""])[0]))
            except ValueError as e:return self.respond(400,{"error":str(e)})
            except Exception:return self.respond(500,{"error":"A helyi jelentés nem olvasható."})
        if p.path=="/api/cordis-status":
            return self.respond(200,{**REFRESH_STATE,"available":cordis.cache_path().is_file()})
        if p.path=="/api/search":
            q=parse_qs(p.query)
            if not SLOTS.acquire(False):return self.respond(429,{"error":"Folyamatban lévő keresés."})
            try: return self.respond(200,gleif_search(q.get("name",[""])[0]))
            except ValueError as e:return self.respond(400,{"error":str(e)})
            except Exception:return self.respond(503,{"error":"A GLEIF-forrás most nem elérhető."})
            finally:SLOTS.release()
        self.respond(404,{"error":"Nem található."})
    def do_POST(self):
        if not self.valid_host(): return self.respond(403,{"error":"Helyi hozzáférés szükséges."})
        origin=self.headers.get("Origin")
        if origin and origin not in {f"http://localhost:{self.server.server_port}",f"http://127.0.0.1:{self.server.server_port}"}:
            return self.respond(403,{"error":"Eltérő webes eredet."})
        if self.path=="/api/registry-import":
            if not origin or self.headers.get("Content-Type","").split(";")[0]!="application/x-ndjson":return self.respond(403,{"error":"Helyi NDJSON import szükséges."})
            if not SLOTS.acquire(False):return self.respond(429,{"error":"Folyamatban lévő lekérdezés."})
            try:
                length=int(self.headers.get("Content-Length",0))
                if not 1<=length<=2*1024**3:raise ValueError("Érvénytelen állományméret (maximum 2 GiB).")
                with tempfile.TemporaryFile() as fp:
                    remaining=length
                    while remaining:
                        part=self.rfile.read(min(1024*1024,remaining))
                        if not part:raise ValueError("Megszakadt a feltöltés.")
                        fp.write(part);remaining-=len(part)
                    fp.seek(0);result=registry_index.import_snapshot(fp)
                return self.respond(200,result)
            except (TypeError,ValueError) as e:return self.respond(400,{"error":str(e)})
            except Exception:return self.respond(500,{"error":"A cégindex importja sikertelen. A korábbi adatok megmaradtak."})
            finally:SLOTS.release()
        if self.path not in {"/api/check","/api/import","/api/save","/api/compare","/api/cordis-refresh","/api/stop"}:return self.respond(404,{"error":"Nem található."})
        if self.headers.get("Content-Type","").split(";")[0]!="application/json":return self.respond(415,{"error":"JSON szükséges."})
        if not SLOTS.acquire(False):return self.respond(429,{"error":"Várd meg a folyamatban lévő lekérdezést."})
        try:
            length=int(self.headers.get("Content-Length",0))
            limit=MAX_PDF*4//3+8192 if self.path=="/api/import" else portfolio.MAX_REPORT+8192 if self.path=="/api/save" else 8192
            if not 1<=length<=limit:raise ValueError("Érvénytelen kérésméret.")
            d=json.loads(self.rfile.read(length))
            if not isinstance(d,dict):raise ValueError("JSON objektum szükséges.")
            if self.path=="/api/stop":
                if not origin:return self.respond(403,{"error":"Csak a helyi webfelületről lehetséges."})
                if REFRESH_LOCK.locked():return self.respond(409,{"error":"Várd meg a folyamatban lévő adatfrissítést."})
                self.respond(200,{"ok":True});threading.Thread(target=self.server.shutdown,daemon=True).start()
                return
            if self.path=="/api/save":return self.respond(200,portfolio.save(d.get("report")))
            if self.path=="/api/compare":return self.respond(200,portfolio.compare_snapshots(portfolio.load(d.get("first","")),portfolio.load(d.get("second",""))))
            if self.path=="/api/cordis-refresh":
                if not REFRESH_LOCK.acquire(False):return self.respond(409,{"error":"Adatfrissítés már fut."})
                REFRESH_STATE.clear();REFRESH_STATE.update(status="running",started_at=dt.datetime.now(dt.timezone.utc).isoformat(),message="A hivatalos CORDIS-állományok letöltése és feldolgozása folyamatban.")
                threading.Thread(target=refresh_worker,daemon=True).start()
                return self.respond(202,dict(REFRESH_STATE))
            if self.path=="/api/import":
                tax=d.get("tax_id","");reg=d.get("registration_number","")
                if not isinstance(tax,str) or not isinstance(reg,str):raise ValueError("Érvénytelen azonosító.")
                if tax:validate_tax(tax)
                raw=base64.b64decode(d.get("pdf",""),validate=True)
                result=import_pdf(raw,d.get("kind",""),tax,reg)
                validate_tax(result["company"]["tax_id"])
                self.respond(200,result)
            else:
                self.respond(200,check_company(d.get("name",""),d.get("tax_id",""),d.get("registration_number",""),d.get("since")))
        except (ValueError,TypeError) as e:self.respond(400,{"error":str(e)})
        except Exception:self.respond(500,{"error":"Nem sikerült összeállítani a jelentést."})
        finally:SLOTS.release()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--port",type=int,default=8765);a=p.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",a.port),Handler) as s:
        print(f"OpenCég: http://127.0.0.1:{s.server_port}",flush=True);s.serve_forever()
if __name__=="__main__":main()
