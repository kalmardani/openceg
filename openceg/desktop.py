"""OpenCég standalone launcher: locally bound web UI and no external hosting."""
import argparse, sys, threading, webbrowser
from .server import Handler,ThreadingHTTPServer,STATIC,VERSION
from .network import https_handler
def main():
    p=argparse.ArgumentParser(description="OpenCég – helyi, előfizetésmentes cégátvilágítás")
    p.add_argument("--port",type=int,default=0)
    p.add_argument("--no-browser",action="store_true")
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:
        for f in ("index.html","app.js","style.css"):
            if not (STATIC/f).is_file():return 1
        https_handler()
        return 0
    with ThreadingHTTPServer(("127.0.0.1",a.port),Handler) as server:
        address=f"http://127.0.0.1:{server.server_port}/"
        if sys.stdout:print("OpenCég "+VERSION+": "+address,flush=True)
        if not a.no_browser:
            threading.Timer(0.3,lambda:webbrowser.open(address,new=2)).start()
        try:server.serve_forever()
        except KeyboardInterrupt:pass
    return 0
if __name__=="__main__":raise SystemExit(main())
