"""Exercise the packaged executable on loopback, with no external network needed."""
import os,subprocess,sys,tempfile,time,json,socket
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import URLError
def main(binary):
    with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    base=f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as tmp:
        env={**os.environ,"OPENCEG_PORTFOLIO_DB":str(Path(tmp)/"portfolio.sqlite3"),"OPENCEG_CORDIS_DB":str(Path(tmp)/"cordis.sqlite3")}
        proc=subprocess.Popen([binary,"--no-browser","--port",str(port)],env=env)
        def get(path):
            with urlopen(base+path,timeout=3) as res:return res.read()
        def post(path,obj):
            req=Request(base+path,data=json.dumps(obj).encode(),headers={"Content-Type":"application/json","Origin":base})
            with urlopen(req,timeout=5) as res:return json.load(res)
        try:
            deadline=time.monotonic()+45
            while time.monotonic()<deadline:
                try:
                    health=json.loads(get("/health"))
                    if health.get("ok"):break
                except (URLError,TimeoutError,ConnectionError):time.sleep(.3)
                if proc.poll() is not None:raise RuntimeError("Frozen app exited before serving.")
            else:raise RuntimeError("Frozen app did not start.")
            assert b"OpenC" in get("/")
            assert b"portfolio" in get("/app.js")
            assert json.loads(get("/api/portfolio"))["snapshots"]==[]
            assert json.loads(get("/api/cordis-status"))["available"] is False
            obj={"company":{"name":"Fiktív Minta Kft.","tax_id":"10537914","registration_number":"01-09-123456"},"checked_at":"2026-01-01T10:00:00+00:00","checks":{},"financials":[]}
            store=post("/api/save",{"report":obj})
            assert len(json.loads(get("/api/portfolio"))["snapshots"])==1
            assert json.loads(get("/api/snapshot?id="+store["id"]))["report"]["company"]["name"]==obj["company"]["name"]
            assert post("/api/stop",{})["ok"]
            proc.wait(timeout=15)
            print("Frozen executable smoke test passed: UI, portfolio, save/load and shutdown")
        finally:
            if proc.poll() is None:proc.terminate();proc.wait(timeout=15)
if __name__=="__main__":main(sys.argv[1])
