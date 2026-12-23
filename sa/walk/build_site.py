"""Build site/walk/ (Building Z Asset Walk) from the Claude app version plus the Firebase adapter.

This repo is public and the app shows the building's drawings, so the app, the plans and the team code are not
kept here in the clear. The source is the "Building Z Asset Walk" app in Clint's Claude account.

  python3 sa/walk/build_site.py APP_FOLDER TEAM_CODE

APP_FOLDER holds index.html, app.js, items.js, plans.js, building.webp and plans/. Needs: pip install cryptography
"""
import os, pathlib, shutil, sys
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
app, code = pathlib.Path(sys.argv[1]), sys.argv[2]
def once(s, a, b):
    assert s.count(a) == 1, (s.count(a), a)
    return s.replace(a, b)
out = (app / "index.html").read_text()
js = lambda f: "<script>\n" + (app / f).read_text().replace("</script", "<\\/script") + "\n</script>"
plans = (app / "plans.js").read_text().replace('.webp"', '.enc"')
out = once(out, '<script src="items.js"></script>', (HERE / "site-shim.html").read_text() + "\n" + js("items.js"))
out = once(out, '<script src="plans.js"></script>', "<script>\n" + plans + "\n</script>")
out = once(out, '<script src="app.js"></script>', js("app.js") + "\n<script>\n" + (ROOT / "sa/dictate/dictate.js").read_text() + "\n</script>")
out = once(out, '<meta name="viewport"', '<meta name="robots" content="noindex,nofollow">\n<meta name="viewport"')
salt = os.urandom(16)
key = AESGCM(PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=200000).derive(code.encode()))
def lock(b): iv = os.urandom(12); return salt + iv + key.encrypt(iv, b, None)
dst = ROOT / "site" / "walk"
if dst.exists(): shutil.rmtree(dst)
(dst / "plans").mkdir(parents=True)
(dst / "app.enc").write_bytes(lock(out.encode()))
for f in sorted((app / "plans").glob("*.webp")): (dst / "plans" / (f.stem + ".enc")).write_bytes(lock(f.read_bytes()))
shutil.copy(HERE / "loader.html", dst / "index.html")
shutil.copy(app / "building.webp", dst / "building.webp")
print("built", dst, len(out))
