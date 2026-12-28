import os,subprocess
from pathlib import Path
files=[str(p) for p in Path("release-assets").iterdir() if p.is_file()]
if not files:raise SystemExit("No release files")
subprocess.run(["gh","release","upload",os.environ["RELEASE_TAG"],*files,"--clobber"],check=True)
