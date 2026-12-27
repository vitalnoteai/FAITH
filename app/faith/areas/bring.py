"""AD09, bringing an agency's records in from another system: what was read, what wasn't, counts that match the file, and a yes before anything is live. Ported from docs/design/faith/1.3/desktop/platform.js.

connector.py reads the export and writes the import down. This page shows it, takes an answer for each thing that wasn't read, and takes the yes. Until then the database hides every row the import brought.
RVW is the review the requirement asks for: 100 flags drawn at random, and a person who didn't build FAITH says which are real."""
import csv, io, random
from collections import defaultdict
from flask import g, make_response, redirect, request
from psycopg.types.json import Jsonb
from .. import adding, connector, engine, leave, store
from ..ui import desk as d
from ..ui.html import el, j
from .needs import many, stamp

BOTH, SEE, SAY = {"Founder", "Administrator"}, {"Founder", "Administrator", "Director of nursing", "Quality lead"}, ("real", "not real", "can't tell")
FIRST = ["Patients on service", "Patients,", "Visits,", "Orders,", "Referrals,", "Claims,", "Documents,"]          # these lead. Every other count is one press away
HERE = "/admin/migrations"

def routes(app, k):
    k.live.add("RVW", path="", needs=[], only=SEE, find=None); k.live.made["RVW"].update(title="Are these flags real?", area="Administration", edition="desktop", role="A nurse who didn't build FAITH", purpose="Read 100 flags drawn at random and say which are real.", rule="A computer draws them and a person answers. FAITH never answers for anybody.")
    def run_(c, n): return c.execute("select r.*, b.name, b.records, b.parts, p.name yes_by from import_run r join batch b using (batch_id) left join person p on p.person_id = r.live_by where r.batch_id = %s", (n,)).fetchone() if str(n).isdigit() else None
    def newest(c, ctx): r = c.execute("select batch_id from import_run order by batch_id desc limit 1").fetchone(); return r and {"run": r["batch_id"]}
    def left(r): return [x for x in r["unread"] if x["id"] not in r["settled"]]
    def lane(name, theirs, ours, ok): return d.wrap("ad-lane", el("span", name), d.progress(100 * min(ours, theirs) / theirs if theirs else 100, "mint" if ok else "warn"), el("span", f"{ours:,} / {theirs:,}", cls="num " + ("mint" if ok else "warn")))
    def step(n, name, under, tone): return d.flex(el("span", str(n), cls="ad-step " + tone), d.sub(name, under))

    @k.screen("AD09", needs=[], only=BOTH, path=HERE + "/<run>", find=newest)
    def bringing(run):
        with k.seen() as c:
            r = run_(c, run); k.note(c, "read", "Bringing records in", run=run)
            who = {p["person_id"]: p["name"] for p in c.execute("select person_id, name from person where person_id = any(%s)", (list({x["by"] for x in (r or {"settled": {}})["settled"].values()}),))}
        if not r: return k.refuse("An import that isn't here", code=404)
        u, bad, live, there = left(r), [x for x in r["checks"] if not x["ok"]], r["live_at"], f"{HERE}/{run}"; main = [x for w in FIRST for x in r["checks"] if x["what"].startswith(w)]; more = [x for x in r["checks"] if x not in main]
        lanes = lambda l: j(lane(x["what"].split(",")[0], x["theirs"], x["ours"], x["ok"]) for x in l); read = sum(x["used"] for x in r["brought"]); file = sum(x["file"] for x in r["brought"]); owners = defaultdict(list)
        for x in r["unread"]: owners[x["owner"]].append(x)
        counts = d.panel(f"{r['source']} · batch {run}", d.stack(d.txt(f"FAITH's count and the file's, at the same moment. {read:,} of the export's {file:,} rows were brought in, as {r['parts']:,} entries in {r['records']:,} records."), el("div", lanes(main)),
            el("details", el("summary", f"All {len(r['checks'])} counts"), lanes(more), cls="ad-more")), d.tag("Live", "mint") if live else d.tag("Nobody sees it yet", "violet"))
        def thing(x):
            s = r["settled"].get(x["id"]); return [d.sub(x["table"].replace("_", " "), x["field"]), d.sub(x["what"], f"{x['why']}. {many(x['rows'], 'row')}"), d.tag(f"{who.get(s['by'], '')} said go ahead", "mint") if s else d.do("Go ahead without it", f"{there}/settle", id=x["id"])]
        groups = [el("details", el("summary", d.between(el("b", o), d.tag(f"{sum(x['id'] not in r['settled'] for x in l)} waiting", "warn") if any(x["id"] not in r["settled"] for x in l) else d.tag("Settled", "mint"))), d.table(["Table and field", "What's different", "Answer"], [thing(x) for x in l], stacks=True),
            d.wrap("pad", d.do(f"Go ahead without all {len(l)}", f"{there}/settle", ask=f"You've read all {len(l)}, and the agency can go on without them?", owner=o)) if any(x["id"] not in r["settled"] for x in l) else "", cls="ad-more", open=len(owners) == 1) for o, l in sorted(owners.items())]
        unread = d.flush("What wasn't read", j(d.wrap("pad", d.txt(f"{many(len(r['unread']), 'thing')} by table and field, under whoever answers for that part here. FAITH guessed at none of them. Each one needs somebody to say the agency can go on without it.")), *groups), d.tag("Live", "mint") if live else d.tag(f"Held by {len(u)}", "red") if u else d.tag("All settled", "mint"))
        yes = live and d.note("Somebody said yes", f"{r['yes_by']}, {stamp(live.isoformat())}. Everybody here sees what their job allows.", "mint") or (d.note("Not yet", " and ".join(x for x in (f"{many(len(bad), 'count')} {'doesn' if len(bad) == 1 else 'don'}'t match the file" if bad else "", f"{many(len(u), 'thing')} that weren't read still {'needs' if len(u) == 1 else 'need'} an answer" if u else "") if x) + ".", "warn") if bad or u else d.btn("Make it live", open="yes", tone="primary"))
        plan = d.panel("The way in", d.stack(step(1, "Read the export", f"Every file matched the export's own list. {many(r['seconds'], 'second')}.", "mint"), step(2, "Match the counts", "Every count matches" if not bad else f"{many(len(bad), 'count')} off", "warn" if bad else "mint"), step(3, "Settle what wasn't read", f"{len(u)} waiting" if u else "All settled", "warn" if u else "mint"), step(4, "Say yes", "The founder or an administrator", "mint" if live else "cyan"), yes))
        back = d.panel("If it isn't right", d.stack(d.field("Where things stood", "This agency was empty before the import"), d.note("Keep the old system open", "Until the yes, nobody here sees any of this. After it, keep the old system open until somebody has worked from FAITH for a while.", "warn")))
        go = d.dialog("yes", "Make it live", d.stack(d.txt(f"Everybody here will see these records, as far as their job allows. The {next((x['n'] for x in r['made'] if x['source'] == 'staff'), 0):,} people who came with them go on the staff list with no sign-in. This can't be turned back off."), d.do("Yes, make it live", f"{there}/live", "primary")))
        return k.desk("AD09", d.cols(1.65, 1, d.wrap("fh-pile", counts, unread), d.wrap("fh-pile", plan, back)), title="Bringing records in", ctx=dict(run=run),
            actions=[d.btn("Mapping", f"{there}/mapping"), d.btn("Get the list", f"{there}/not-read.csv"), d.btn("Are the flags real?", f"{there}/review") if live else "", "" if live else d.do("Count it again", f"{there}/count", "primary")], dialogs=[go] if not live and not bad and not u else [])

    @app.get(HERE)
    def ad_runs():
        g.sid = "AD09"
        if g.me["role"] not in BOTH: return k.refuse("Bringing records in")
        with k.seen() as c: r = newest(c, None); full = c.execute("select 1 from batch where added_by = 'FAITH-LOADER' limit 1").fetchone()
        if r: return redirect(f"{HERE}/{r['run']}")
        return k.desk("AD09", d.panel("Nobody has brought records in here", d.stack(d.txt("An export goes into an agency of its own, with its own database, and never on top of one that has patients." if full else "This agency is empty and ready for one."), d.txt("Whoever runs the computer types this. MAPPING is a folder in faith/mappings that says where each field comes from."), el("pre", "python3 -m faith.connector look MAPPING FOLDER\npython3 -m faith.connector load MAPPING FOLDER NEWNAME", cls="lv-line", tabindex="0"), d.txt("The first line only says what FAITH would read. The second brings it in, and nobody sees any of it until somebody says yes on this page."))), title="Bringing records in", tabset=False)

    @app.get(HERE + "/<run>/mapping")
    def ad_mapping(run):
        if g.me["role"] not in BOTH: return k.refuse("The mapping of an import")
        with k.seen() as c: r = run_(c, run); k.note(c, "read", "The mapping of an import", run=run)
        if not r: return k.refuse("An import that isn't here", code=404)
        m = connector.Mapping(r["mapping"]); say = {"always": "The same on every one", "rows": "From several rows", "count": "Counted from several rows", "first": "The first names", "last": "The last word of the name", "plus": "That many minutes later", "age": "Whole years on the last day of the export", "scores": "The ten scores", "total": "The ten added up", "item": "One of Medicare's own items"}
        how = lambda f: (lambda a, b: f"Their word, turned into ours ({b})" if a in ("words", "value", "list") else say.get(a, "As it is"))(*f["how"].partition(":")[::2])
        parts = [el("details", el("summary", d.between(d.sub(x["record"].replace("-", " ").capitalize(), f"From {x['table']}" + (f", where {x['only'].replace('!=', ' isn’t ').replace('|', ' or ').replace('=', ' is ')}" if x["only"] else "") + (f". {x['note']}" if x["note"] else "")), d.txt(many(len(m.fields[x["part"]]), "field")))), d.table(["Field here", "Where it comes from", "How"], [[f["field"].replace("_", " "), el("code", f["from"]), how(f)] for f in m.fields[x["part"]]], stacks=True), cls="ad-more") for x in m.records]
        lists = [el("details", el("summary", d.between(el("b", n.capitalize()), d.txt(many(len(l), "word")))), d.table(["Theirs", "Ours"], [[a, b or "Nothing"] for a, b in l.items()]), cls="ad-more") for n, l in m.words.items()]
        return k.desk("AD09", d.cols(1.65, 1, d.flush("Where each field comes from", j(parts)), d.wrap("fh-pile", d.panel("It's kept as files", d.stack(d.txt(f"faith/mappings/{m.name}. A person can open them, and changing one changes how the next import reads."), d.txt("A word that isn't in the list isn't guessed. It's left out and it shows on the page before."))), d.flush("Their words and ours", j(lists)))), title="How it was read", ctx=dict(run=run), actions=[d.btn("Back to the import", f"{HERE}/{run}")], tabset=False)

    @app.get(HERE + "/<run>/not-read.csv")
    def ad_list(run):
        if g.me["role"] not in BOTH: return k.refuse("What an import didn't read")
        with k.seen() as c: r = run_(c, run); k.note(c, "read", "Took the list of what wasn't read", run=run)
        if not r: return k.refuse("An import that isn't here", code=404)
        f = io.StringIO(); w = csv.writer(f); w.writerow(["table", "field", "what", "why", "rows", "who answers", "answered"]); w.writerows([leave.plain(v) for v in (x["table"], x["field"], x["what"], x["why"], x["rows"], x["owner"], "yes" if x["id"] in r["settled"] else "no")] for x in r["unread"])
        o = make_response(f.getvalue()); o.headers.update({"Content-Type": "text/csv; charset=utf-8", "Content-Disposition": f'attachment; filename="not-read-{run}.csv"'}); return o

    @k.change(HERE + "/<run>/settle", only=BOTH)
    def ad_settle(run):
        with k.seen() as c:
            r = run_(c, run)
            if not r or r["live_at"]: return k.back("There's nothing to settle.", to=f"{HERE}/{run}")
            f = request.form; now = k.now(c).isoformat(timespec="minutes"); new = {x["id"]: dict(by=g.me["person_id"], at=now) for x in left(r) if x["id"] == f.get("id") or f.get("owner") and x["owner"] == f["owner"]}
            c.execute("update import_run set settled = settled || %s where batch_id = %s and live_at is null", (Jsonb(new), run)); k.note(c, "changed", "Said an import can go on without something it didn't read", run=run, things=len(new))
        return k.back(f"{many(len(new), 'thing')} settled." if new else "That one's settled already.", to=f"{HERE}/{run}")

    @k.change(HERE + "/<run>/count", only=BOTH)
    def ad_count(run):
        """Counts FAITH's side again, from the database as it is this minute, and lays it beside what the file said."""
        with k.seen() as c:
            if not (r := run_(c, run)): return k.refuse("An import that isn't here", code=404)
            got = {x["what"]: x for x in c.execute("select * from import_counts(%s)", (run,))}; checks = [dict(x, ours=(n := got[x["what"].split(",")[0].lower().replace(" ", "-")]["n"]), ok=n == x["theirs"]) if x["what"].split(",")[0].lower().replace(" ", "-") in got and x["what"].endswith("own number") else x for x in r["checks"]]
            if not r["live_at"]: c.execute("update import_run set checks = %s where batch_id = %s", (Jsonb(checks), run))
            k.note(c, "read", "Counted an import again", run=run); off = sum(not x["ok"] for x in checks)
        return k.back(f"Counted again just now. {many(off, 'count')} off." if off else "Counted again just now. Every count matches.", to=f"{HERE}/{run}")

    @k.change(HERE + "/<run>/live", only=BOTH)
    def ad_live(run):
        with k.seen() as c:
            r = run_(c, run)
            if not r or r["live_at"] or left(r) or any(not x["ok"] for x in r["checks"]): return k.back("It can't go live yet. The page says what it's waiting for.", to=f"{HERE}/{run}")
            c.execute("select go_live(%s)", (run,)); k.note(c, "changed", "Made an import live", run=run)
        engine._kept.clear(); return k.back("It's live. The first page takes a few minutes, because FAITH works everything out for the first time.", to=f"{HERE}/{run}")

    # ---- 100 flags for a nurse who didn't build FAITH

    def open_flags(c):
        """Every flag that's open right now, the same ones the pages show. A late first visit is a date and a flag too, and it's drawn once."""
        out, had = [], set()
        for r in c.execute("select source, record_key, patient_id, body from worked_out where source like 'mismatch-%%' and body->>'state' = 'open' or source = 'clock' and body->>'state' in ('done late', 'overdue') order by source = 'clock', source, record_key"):
            b = r["body"]; kind = b.get("flag") if r["source"] != "clock" else adding.DATES.get(b.get("limit"))
            if r["source"] != "clock": had.add((r["patient_id"], kind, b.get("due")))
            elif (r["patient_id"], kind, b.get("due")) in had: continue
            if kind and r["patient_id"]: out.append(dict(key=f"{r['source']}|{r['record_key']}", patient=r["patient_id"], kind=kind, says=b.get("sentence") or b.get("why") or "A date was missed", opened=b.get("opened_at") or b.get("due")))
        return out
    def draws(c): return store.find(c, "flag-draw")
    def answers(c, draw): return {r["body"]["flag"]: r["body"] for r in store.find(c, "flag-answer") if r["body"]["draw"] == draw}

    @k.screen("RVW", path=HERE + "/<run>/review")
    def reviewing(run):
        with k.seen() as c:
            r = run_(c, run) if g.me["role"] in BOTH else {"source": s_name}; k.note(c, "read", "The flags a nurse reviews"); l = draws(c); draw = l[-1] if l else None; got = answers(c, draw["key"]) if draw else {}
            names = {p["record_key"]: f"{p['body']['first']} {p['body']['last']}" for p in c.execute("select record_key, body from record where source = 'patients' and record_key = any(%s)", ([x["patient"] for x in draw["body"]["flags"]] if draw else [],))}
        if not r: return k.refuse("An import that isn't here", code=404)
        by = sorted({(a["name"], a["license"]) for a in got.values()}); n = {w: sum(a["says"] == w for a in got.values()) for w in SAY}; at = f"{HERE}/{run}/review"
        head = d.note("Nobody has done this yet", "It needs a nurse who didn't build FAITH. A computer can draw the flags and can't say which are real." if draw else "It needs a nurse who didn't build FAITH. Draw the flags first.", "warn") if not got else d.note(f"{len(got)} of {len(draw['body']['flags'])} answered", "By " + " and ".join(f"{a}, {b}" for a, b in by) + ".", "cyan" if len(got) < len(draw["body"]["flags"]) else "mint")
        if not draw: return k.desk("RVW", d.wrap("fh-pile", head, d.panel("Draw 100 flags", d.stack(d.txt("FAITH picks 100 of the flags that are open now, by chance and not by kind, and keeps the list so everybody answers the same ones."), d.wrap("flex", d.do("Draw them", f"{at}/draw", "primary"))))), ctx=dict(run=run), actions=[d.btn("Back to the import", f"{HERE}/{run}")] if g.me["role"] in BOTH else [])
        b = draw["body"]; nxt = next((x for x in b["flags"] if x["key"] not in got), None); pick = request.args.get("n", ""); x = b["flags"][int(pick) - 1] if pick.isdigit() and 0 < int(pick) <= len(b["flags"]) else nxt; me = request.cookies.get("faith_reviewer", "|").split("|", 1)
        ask = d.panel(f"Flag {b['flags'].index(x) + 1} of {len(b['flags'])}", d.stack(d.sub(adding.called(x["kind"]), f"{names.get(x['patient'], x['patient'])} · {x['patient']}"), d.well(el("p", x["says"])), d.btn("Open the chart", f"/patients/{x['patient']}", target="_blank"),
            d.form(f"{at}/answer", d.say("name", "Your name", value=me[0], need=True), d.say("license", "Your license", value=me[-1], need=True, hint="Like RN"), d.say("outside", "I didn't build FAITH, and I read the chart myself", "checkbox", "", need=True), d.say("says", "Is it real?", options=[("", "Choose one"), ("real", "Real. Somebody should do something about it"), ("not real", "Not real"), ("can't tell", "The chart doesn't say")], value=(got.get(x["key"]) or {}).get("says", ""), need=True), d.say("words", "Why, in your words", rows=3, value=(got.get(x["key"]) or {}).get("words", "")), save="Save and go to the next", draw=draw["key"], flag=x["key"]))) if x else d.panel("All of them are answered", d.txt("Thank you."))
        tone = {"real": "red", "not real": "mint", "can't tell": "warn"}; rows = [d.R(str(i), d.sub(adding.called(y["kind"]), names.get(y["patient"], y["patient"])), d.tag(got[y["key"]]["says"].capitalize(), tone[got[y["key"]]["says"]]) if y["key"] in got else d.tag("Not answered", ""), href=f"{at}?n={i}", on=y is x) for i, y in enumerate(b["flags"], 1)]
        return k.desk("RVW", d.wrap("fh-pile", head, d.stats(("Real", n["real"], "Somebody should act on it", "red"), ("Not real", n["not real"], "The flag was wrong", "mint"), ("Can't tell", n["can't tell"], "The chart doesn't say", "warn"), ("Not answered", len(b["flags"]) - len(got), f"Of {len(b['flags'])} drawn from {b['of']:,}", "")),
            d.cols(1, 1, ask, d.flush("What was drawn", d.table(["", "Flag", "Answer"], rows))), d.txt(f"Drawn {stamp(b['at'])} from every flag that was open then. This says how many of these {len(b['flags'])} are real. It doesn't say what FAITH didn't see.")), ctx=dict(run=run), actions=[d.btn("Back to the import", f"{HERE}/{run}")] if g.me["role"] in BOTH else [])
    s_name = k.s["name"]

    @k.change(HERE + "/<run>/review/draw", only=SEE)
    def rvw_draw(run):
        k.fresh(whole=True)
        with k.seen() as c:
            if draws(c): return k.back("They're drawn already. Everybody answers the same ones.", to=f"{HERE}/{run}/review")
            l = open_flags(c)
            if not l: return k.back("There are no open flags to draw from.", to=f"{HERE}/{run}/review")
            got = random.SystemRandom().sample(l, min(100, len(l))); store.put(c, "flag-draw", store.new_key("flag-draw"), dict(at=k.now(c).isoformat(timespec="minutes"), by=g.me["person_id"], of=len(l), flags=got), why="Drew flags for a nurse to review"); k.note(c, "changed", "Drew flags for a nurse to review", drawn=len(got), of=len(l))
        return k.back(f"{len(got)} drawn by chance from {len(l):,}.", to=f"{HERE}/{run}/review")

    @k.change(HERE + "/<run>/review/answer", only=SEE)
    def rvw_answer(run):
        f = {n: " ".join(request.form.get(n, "").split())[:400] for n in ("name", "license", "says", "words", "flag", "draw")}; there = f"{HERE}/{run}/review"
        if not (f["name"] and f["license"] and f["says"] in SAY and request.form.get("outside")): return k.back("Say who you are, that you didn't build FAITH, and what you found.", to=there, again=True)
        with k.seen() as c:
            draw = next((r for r in draws(c) if r["key"] == f["draw"]), None)
            if not draw or f["flag"] not in {x["key"] for x in draw["body"]["flags"]}: return k.back("That flag isn't one of the ones drawn.", to=there)
            i = [x["key"] for x in draw["body"]["flags"]].index(f["flag"]) + 1; store.put(c, "flag-answer", f"{f['draw']}-{i:03d}", dict(f, by=g.me["person_id"], at=k.now(c).isoformat(timespec="minutes")), why="A nurse said whether a flag is real"); k.note(c, "changed", "Said whether a flag is real", draw["body"]["flags"][i - 1]["patient"], says=f["says"])
        r = k.back("Saved.", to=there); r.set_cookie("faith_reviewer", f"{f['name']}|{f['license']}".encode("ascii", "ignore").decode()[:120], max_age=43200, httponly=True, samesite="Strict"); return r
