"""Build site/install/ from the Claude app version plus the Firebase adapter.

This repo is public and the app describes the building's door locks, so neither the app's source nor the team
code is kept here. The source is the "Building Z IT Install" app in Clint's Claude account.

  python3 sa/install/build_site.py APP_FOLDER TEAM_CODE

APP_FOLDER holds index.html and its files. Needs: pip install cryptography
"""
import os, pathlib, shutil, sys
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
app, code = pathlib.Path(sys.argv[1]), sys.argv[2]
src = (app / "index.html").read_text()
i = src.rindex("<script>\n{")
out = src[:i] + (HERE / "site-shim.html").read_text() + "\n" + src[i:]
out = out.replace('<meta name="viewport"', '<meta name="robots" content="noindex,nofollow">\n<meta name="viewport"', 1)
salt, iv = os.urandom(16), os.urandom(12)
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=200000).derive(code.encode())
dst = ROOT / "site" / "install"
if dst.exists(): shutil.rmtree(dst)
dst.mkdir(parents=True)
(dst / "app.enc").write_bytes(salt + iv + AESGCM(key).encrypt(iv, out.encode(), None))
shutil.copy(HERE / "loader.html", dst / "index.html")
for f in app.iterdir():
    if f.name != "index.html": shutil.copy(f, dst / f.name)
print("built", dst, len(out))
