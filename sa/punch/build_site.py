"""Build site/punch/ from the Claude app version (sa/punch/app/index.html) plus the Firebase adapter."""
import pathlib, shutil
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
src = (HERE / "app" / "index.html").read_text()
shim = (HERE / "site-shim.html").read_text()
i = src.index("<script>\n{")
out = src[:i] + shim + "\n" + src[i:]
out = out.replace('<meta name="viewport"', '<meta name="robots" content="noindex,nofollow">\n<meta name="viewport"', 1)
dst = ROOT / "site" / "punch"
if dst.exists(): shutil.rmtree(dst)
dst.mkdir(parents=True)
(dst / "index.html").write_text(out)
for f in (HERE / "app").iterdir():
    if f.name != "index.html": shutil.copy(f, dst / f.name)
print("built", dst, len(out))
