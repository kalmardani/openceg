"""Build an OS-native portable OpenCég archive from the current source checkout."""
import hashlib,os,platform,shutil,subprocess,sys,tarfile,zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
OUTPUT=ROOT/"release-assets"
NAME="OpenCeg"
def main():
    os.chdir(ROOT)
    system=platform.system()
    arch=platform.machine().lower()
    if arch in ("amd64","x86_64"):arch="x64"
    elif arch in ("aarch64","arm64"):arch="arm64"
    else:raise SystemExit("Unsupported architecture: "+arch)
    stamp={"Darwin":"macOS","Windows":"Windows","Linux":"Linux"}[system]+"-"+arch
    args=[sys.executable,"-m","PyInstaller","--noconfirm","--clean","--noupx","--name",NAME,"--add-data","openceg/static:openceg/static","--collect-data","certifi","--collect-data","pypdf"]
    if system=="Darwin":args+=["--onedir","--windowed","--osx-bundle-identifier","hu.openceg.desktop"]
    elif system=="Windows":args+=["--onefile","--windowed"]
    else:args+=["--onefile"]
    subprocess.run(args+["openceg-launch.py"],check=True)
    dist=ROOT/"dist"
    binary=dist/(NAME+".app")/"Contents"/"MacOS"/NAME if system=="Darwin" else dist/(NAME+".exe" if system=="Windows" else NAME)
    subprocess.run([str(binary),"--self-test"],check=True,timeout=60)
    # Test the frozen executable as a real local HTTP server.
    subprocess.run([sys.executable,str(ROOT/"packaging"/"smoke.py"),str(binary)],check=True,timeout=85)
    OUTPUT.mkdir(exist_ok=True)
    basename=f"OpenCeg-{stamp}"
    archive=OUTPUT/(basename+(".tar.gz" if system=="Linux" else ".zip"))
    if system=="Darwin":
        subprocess.run(["ditto","-c","-k","--sequesterRsrc","--keepParent",str(dist/(NAME+".app")),str(archive)],check=True)
    elif system=="Windows":
        with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED) as z:
            z.write(binary,"OpenCeg.exe");z.write(ROOT/"packaging"/"START.txt","OLVASS_EL.txt");z.write(ROOT/"LICENSE","LICENSE.txt")
    else:
        with tarfile.open(archive,"w:gz") as z:
            z.add(binary,arcname="OpenCeg");z.add(ROOT/"packaging"/"START.txt",arcname="OLVASS_EL.txt");z.add(ROOT/"LICENSE",arcname="LICENSE.txt")
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    (OUTPUT/(archive.name+".sha256")).write_text(digest+"  "+archive.name+"\n",encoding="utf-8")
    print(f"Built {archive.name}, {archive.stat().st_size} bytes, SHA-256 {digest}")
if __name__=="__main__":main()
