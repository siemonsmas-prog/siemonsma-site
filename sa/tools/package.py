"""Builds the home page and packages the whole site for Netlify.

  python3 tools/package.py            -> ../site/ and ../site/siemonsma-site.zip
  python3 tools/package.py --preview  -> home/preview.html and request/preview.html (single files, for the claude.ai previews)

Site layout: / is the home page, /tracker/ is the project tracker (public/), /request/ is the public request form.
Run build.py and configure.py first so public/ is current.
"""
import base64, html, json, pathlib, re, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent.parent
SRC = (HERE / "home" / "home.src.html").read_text()
REQ = (HERE / "request" / "request.src.html").read_text()
VOICE = (HERE / "voice" / "voice.src.html").read_text()  # operators' voice reports (unlisted page)
# Clint turned the voice reports off for now (2026-10-09). True brings back /voice/ and its home page button and strip.
VOICE_ON = False
def voice_blocks(s):
    keep, drop = ("voice", "novoice") if VOICE_ON else ("novoice", "voice")
    s = re.sub(r"<!--%s-->.*?<!--/%s-->" % (drop, drop), "", s, flags=re.S)
    return s.replace("<!--%s-->" % keep, "").replace("<!--/%s-->" % keep, "")
# Building list lives in the tracker source (const BUILDINGS); the request form's dropdown is generated from it.
_B = re.search(r"const BUILDINGS=(\[.*?\]\])\s*\n?\s*\.map", (HERE.parent / "project-tracker.html").read_text(), re.S)
BUILDINGS = sorted(json.loads(_B.group(1)), key=lambda b: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", b[0])])
BLDG_OPTIONS = "".join(f'<option value="{html.escape(b[0])}">{html.escape(b[0])} · {html.escape(b[1])}</option>' for b in BUILDINGS)
IMGS = ["hero", "projects", "equipment", "facilities", "documents", "tools"]
PREVIEW_TRACKER = "https://claude.ai/artifact/MjokkX6mXjEaUNbPoZgq55"
PREVIEW_HOME = "https://claude.ai/artifact/24NUMwDYFEptnUb7mGcMkC"
PREVIEW_REQUEST = "https://claude.ai/artifact/2AWcuouVSpUqVngmJNKV5X"
NEW_TAB = ' target="_blank" rel="noopener"'

def check(s):
    assert "__" not in s.replace("__proto__", ""), "unfilled placeholder"
    return s

def fill(img, tracker, target, request, voice="voice/", wo="work-orders/", maint="maintenance/", occ="occupancy/"):
    s = voice_blocks(SRC).replace("__OCC_URL__", occ).replace("__MAINT_URL__", maint).replace("__WO_URL__", wo).replace("__VOICE_URL__", voice).replace("__TRACKER_URL__", tracker).replace("__TRACKER_TARGET__", target).replace("__REQUEST_URL__", request)
    for k in IMGS:
        s = s.replace(f"__IMG_{k}__", img(k))
    return check(s)

def fill_request(home, tracker, target, mode, src=REQ):
    s = src
    for k, v in {"__HOME_URL__": home, "__TRACKER_URL__": tracker, "__LINK_TARGET__": target, "__MODE__": mode,
                 "__CONFIG_TAG__": '<script src="../tracker/config.js"></script>' if mode == "live" else "",
                 "__FB_MODULE__": "../tracker/vendor/firebase.js", "__BLDG_OPTIONS__": BLDG_OPTIONS}.items():
        s = s.replace(k, v)
    return check(s)

if "--preview" in sys.argv:
    data = lambda k: "data:image/jpeg;base64," + base64.b64encode((HERE / "home/img" / f"{k}.jpg").read_bytes()).decode()
    out = HERE / "home" / "preview.html"
    out.write_text(fill(data, PREVIEW_TRACKER, NEW_TAB, PREVIEW_REQUEST, "https://siemonsma.org/voice/", "https://siemonsma.org/work-orders/", "https://siemonsma.org/maintenance/", "https://siemonsma.org/occupancy/"))
    print("wrote", out)
    out = HERE / "request" / "preview.html"
    out.write_text(fill_request(PREVIEW_HOME, PREVIEW_TRACKER, NEW_TAB, "preview"))
    print("wrote", out)
    out = HERE / "voice" / "preview.html"
    out.write_text(fill_request(PREVIEW_HOME, PREVIEW_TRACKER, NEW_TAB, "preview", VOICE))
    print("wrote", out)
    sys.exit()

site = HERE.parent / "site"
shutil.rmtree(site, ignore_errors=True)
(site / "assets").mkdir(parents=True)
for k in IMGS:
    shutil.copy(HERE / "home/img" / f"{k}.jpg", site / "assets" / f"{k}.jpg")
shutil.copy(HERE / "public/icons/icon-192.png", site / "assets/icon-192.png")
shutil.copy(HERE / "public/icons/icon-180.png", site / "assets/icon-180.png")
shutil.copy(HERE / "public/icons/favicon-64.png", site / "assets/favicon-64.png")
body = fill(lambda k: f"assets/{k}.jpg", "tracker/", "", "request/")
HEAD = ('<!doctype html>\n<html lang="en"><head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
        '<meta name="theme-color" content="#0b111b">\n')
(site / "request").mkdir()
req = fill_request("../", "../tracker/", "", "live")
(site / "request" / "index.html").write_text(
    HEAD + '<link rel="icon" type="image/png" href="../assets/favicon-64.png">\n'
    + req.replace('<svg width="0"', '</head><body>\n<svg width="0"', 1) + "\n</body></html>\n")
if VOICE_ON:
  (site / "voice").mkdir()
  (site / "voice" / "index.html").write_text(
    HEAD + '<link rel="icon" type="image/png" href="../assets/favicon-64.png">\n<link rel="apple-touch-icon" href="../assets/icon-180.png">\n'
    + fill_request("../", "../tracker/", "", "live", VOICE).replace('<svg width="0"', '</head><body>\n<svg width="0"', 1) + "\n</body></html>\n")
(site / "index.html").write_text(
    '<!doctype html>\n<html lang="en"><head>\n<meta charset="utf-8">\n'
    '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
    '<meta name="theme-color" content="#0b111b">\n'
    '<link rel="icon" type="image/png" href="assets/favicon-64.png">\n'
    '<link rel="apple-touch-icon" href="assets/icon-180.png">\n'
    + body.replace("<svg width=\"0\"", "</head><body>\n<svg width=\"0\"", 1)
    + "\n</body></html>\n")
# the tracker used to live at the site root; this retires its old service worker there
(site / "sw.js").write_text("self.addEventListener('install',()=>self.skipWaiting());\n"
                            "self.addEventListener('activate',e=>e.waitUntil(self.registration.unregister()));\n")
shutil.copytree(HERE / "public", site / "tracker", ignore=shutil.ignore_patterns("*.template"))
# Clint's open Limble work orders; data comes from the Limble connector after a Firebase sign-in check
(site / "work-orders").mkdir()
shutil.copy(HERE / "work-orders/work-orders.src.html", site / "work-orders" / "index.html")
# public maintenance request page: links into Limble's request forms, no sign-in
(site / "maintenance").mkdir()
shutil.copy(HERE / "maintenance/maintenance.src.html", site / "maintenance" / "index.html")
# private new building page: checklist and messages for the occupancy team (sign-in, team list in Firestore)
(site / "occupancy").mkdir()
shutil.copy(HERE / "occupancy/occupancy.src.html", site / "occupancy" / "index.html")
# Building Z punch list (unlisted, noindex): the Claude app in sa/punch/app + Firebase adapter; team code in the link
import subprocess, sys as _sys
subprocess.run([_sys.executable, str(HERE / "punch/build_site.py")], check=True)
# crew tag/nameplate photo app for Limble (photos go to Clint's Google Drive through his Apps Script; set the /exec URL in tags/config.js)
shutil.copytree(HERE / "tags", site / "tags")
# talk to type: every page gets the mic for its text boxes (dictate/dictate.js, inlined so it works offline too)
DICTATE = "<script>\n" + (HERE / "dictate" / "dictate.js").read_text() + "</script>\n"
for page in site.rglob("*.html"):
    s = page.read_text()
    if "__dictateLoaded" not in s and "</body>" in s:
        i = s.rindex("</body>")
        page.write_text(s[:i] + DICTATE + s[i:])
# Building Z 3D tour (hidden link, noindex; not linked from the home page): index.html picks
# exterior.html or office.html by the #view tag. Copied after the dictate step so the pages stay
# as built; left out of the zip to keep it small.
(site / "building-z").mkdir()
zipbase = HERE.parent / "siemonsma-site"
shutil.make_archive(str(zipbase), "zip", site)
shutil.move(str(zipbase) + ".zip", site / "siemonsma-site.zip")
shutil.rmtree(site / "building-z"); shutil.copytree(HERE / "building-z", site / "building-z")
print("built", site, "and", site / "siemonsma-site.zip")
