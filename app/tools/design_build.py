"""Copies what the app needs from the design packages: their styles, word for word, and the list of screens.
Run it again only if a design edition changes:  python3 tools/design_build.py"""
import csv, json, os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
D = os.path.join(ROOT, "docs", "design", "faith"); OUT = os.path.join(ROOT, "app", "faith")
read = lambda *p: open(os.path.join(D, *p), encoding="utf-8").read()

FONTS = "".join(f'@font-face{{font-family:{n};src:url({n.lower()}-{w}.woff2);font-weight:{w};font-display:swap}}' for n, w in (("Inter", 400), ("Inter", 700), ("Manrope", 400), ("Manrope", 700)))
HERO = '.hero{background-image:linear-gradient(90deg,#060e1b,transparent 32%),linear-gradient(0deg,#060e1b,transparent 28%),url(reference.jpg);background-size:100% 100%,100% 100%,225% auto;background-position:right top;background-repeat:no-repeat}'

def css(name, parts, more=""):
    t = "/* Made by tools/design_build.py from docs/design/faith. Don't edit it here. Our own additions are in the -more.css file beside it. */\n" + FONTS + "".join(f"\n/* {'/'.join(p)} */\n" + read(*p) for p in parts) + more
    open(os.path.join(OUT, "static", name), "w", encoding="utf-8").write(t)

css("desk.css", [("1.3", "desktop", f + ".css") for f in ("design", "desktop", "home", "schedule", "encounter", "fix")], HERO)
css("flow.css", [("1.3", f + ".css") for f in ("style", "intake", "needs", "adapt", "partners", "family")])

screens = {}
part = {r["screen_id"]: r["part_of_the_product"] for r in csv.DictReader(open(os.path.join(ROOT, "registers", "DESKTOP-SCREENS.csv"), encoding="utf-8"))}
for b in json.loads(read("1.3", "desktop", "index.json")):
    screens[b["id"]] = dict(edition="desk", title=b["title"], area=b["area"], role=b["role"], path=b["path"], purpose=b["purpose"], rule=b["rule"], part=part[b["id"]])
for b in json.loads(read("1.3", "index.json")):
    screens[b["id"]] = dict(edition="flow", title=b["title"], area=b["group"], role=b["role"], path="", purpose=b["rule"], rule=b["edge"], part="")
json.dump(screens, open(os.path.join(OUT, "screens.json"), "w", encoding="utf-8"), indent=0, ensure_ascii=False)
print(len(screens), "screens")
