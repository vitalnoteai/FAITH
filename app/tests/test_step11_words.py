"""HH-722: until a contract measures it, nobody says FAITH improves outcomes, saves time or money, or beats anyone. Read here in every sentence FAITH can show, in its own files and on the pages a buyer sees."""
import ast, csv, glob, html, os, re
import pytest

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FAITH = os.path.join(APP, "faith")
WHO = r"(?:FAITH|ADAPT|Vitalnote|this (?:product|software|system|app))"
CLAIM = re.compile("|".join((rf"\b{WHO}(?: can| will| has| helps?)? (?:improv|sav(?:e|es|ed) (?!what|your|the|a |it|this|every|each|nothing|as )|reduc|lower(?:s|ed)|cuts?\b|prevents?|beats?|outperform|speeds)", r"\b(?:saves?|saving) (?:nurses?|clinicians?|staff|agencies|you|your team)? ?(?:time|money|hours|minutes|dollars)\b",
    r"\b(?:better|faster|smarter|more accurate|cheaper) than (?:SHP|Strategic|Homecare Homebase|Axxess|WellSky|KanTime|MatrixCare|any|other|a (?:nurse|coder|person))", r"\b(?:proven to|clinically proven|guaranteed?|clinically validated|industry.leading|best.in.class|state.of.the.art|revolutionary|game.chang)", r"\bimprov(?:es|ed|ing)? (?:patient )?outcomes\b", r"\breturn on investment\b|\bROI\b")), re.I)
OK = ("A change that saves time in one place can cost it in another", "Customer ROI in USD")          # a warning, and the name of a measure that's only an idea and has no number

def said_in(path):
    """Every string a file could put on a page, joined where the code joins them. Notes to whoever reads the code aren't on a page."""
    t = open(path, encoding="utf-8").read()
    if not path.endswith(".py"): return [t]
    tree = ast.parse(t); notes = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr)}
    return ["".join(v.value if isinstance(v, ast.Constant) else "…" for v in n.values) if isinstance(n, ast.JoinedStr) else n.value for n in ast.walk(tree) if (isinstance(n, ast.JoinedStr) or isinstance(n, ast.Constant) and isinstance(n.value, str)) and id(n) not in notes]

def claims(text): return [m[0] for m in CLAIM.finditer(text) if not any(o in text[max(0, m.start() - 80):m.end() + 80] for o in OK)]

def test_the_search_would_notice_a_claim():
    for bad in ("FAITH improves outcomes", "FAITH saves time", "saves nurses hours", "saves money", "FAITH helps reduce hospital stays", "more accurate than a coder", "better than SHP", "clinically validated", "This product cuts denials"): assert claims(bad), bad
    for fine in ("FAITH saves what you typed", "It saved every word", "He's better than yesterday", "Nothing was saved", "Improved"): assert not claims(fine), fine

def test_no_file_holds_a_sentence_that_claims_more_than_was_measured():
    files = [f for e in ("py", "js", "json", "html", "csv") for f in glob.glob(f"{FAITH}/**/*.{e}", recursive=True)] + [f for f in (os.path.join(APP, "README.md"), os.path.join(APP, "..", "README.md")) if os.path.exists(f)]; assert len(files) > 60
    found = {os.path.relpath(f, APP): c for f in files if (c := [x for t in said_in(f) for x in claims(t)])}; assert not found, found

def test_what_a_buyer_sees_gives_two_numbers_and_where_they_came_from(cody, staff):
    rows = [r for r in csv.DictReader(open(os.path.join(APP, "scorer", "results.csv"), encoding="utf-8")) if r["what"] == "flags"]; last = [r for r in rows if (r["note"], r["at"]) == (rows[-1]["note"], rows[-1]["at"])]; caught, planted, false = (sum(int(r[k] or 0) for r in last) for k in ("caught", "planted", "false"))
    text = lambda u: re.sub(r"\s+", " ", html.unescape(re.sub(r"<script.*?</script>|<[^>]+>", " ", cody.text(u), flags=re.S)))
    for u in ("/", "/more", "/go/AS01", "/go/AS02", "/go/AS05", "/go/ME01", "/go/EX01", "/go/IN05", "/quality/shp", "/go/ADP1", "/go/BD01", "/guide"):
        r = cody.c.get(u, follow_redirects=True); assert r.status_code in (200, 403, 404), u; assert not claims(re.sub(r"<[^>]+>", " ", r.get_data(as_text=True))), u
    t = text(cody.get("/go/AS02").headers.get("Location", "/go/AS02")); assert f"{caught:,}" in t and f"{false:,}" in t and "made-up" in t.lower(), (caught, planted, false, t[:800])
