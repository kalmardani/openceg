"""Local web interface. No external scripts, analytics, write-to-disk or account requirements."""
import argparse, base64, json, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from .core import check_company, gleif_search, validate_tax
from .documents import import_pdf, MAX_PDF

STATIC=Path(__file__).parent/"static"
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
        if p.path=="/health": return self.respond(200,{"ok":True,"version":"0.2.0"})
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
        if self.path not in {"/api/check","/api/import"}:return self.respond(404,{"error":"Nem található."})
        if self.headers.get("Content-Type","").split(";")[0]!="application/json":return self.respond(415,{"error":"JSON szükséges."})
        if not SLOTS.acquire(False):return self.respond(429,{"error":"Várd meg a folyamatban lévő lekérdezést."})
        try:
            length=int(self.headers.get("Content-Length",0))
            if not 1<=length<=(MAX_PDF*4//3+8192 if self.path=="/api/import" else 8192):raise ValueError("Érvénytelen kérésméret.")
            d=json.loads(self.rfile.read(length))
            if not isinstance(d,dict):raise ValueError("JSON objektum szükséges.")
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
