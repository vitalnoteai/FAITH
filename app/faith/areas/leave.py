"""LEV, an agency leaving (HH-692). One page, five steps: make the export, open it, say you did, load it somewhere empty and compare, and then destroy this copy. leave.py does the work.

Somebody at the agency confirms the export and the founder destroys the copy, so it's always two people. Afterward every address here answers with the proof and nothing else."""
import json, os, tempfile, zipfile
import psycopg
from flask import Flask, abort, g, jsonify, request, send_file
from werkzeug.exceptions import NotFound
from .. import access, db, leave, settings
from ..ui import desk as d
from markupsafe import Markup
from ..ui.html import el, j
from .needs import many

HERE = "/practice/leaving"
day = lambda t: t.astimezone().strftime("%b %-d, %Y, %-I:%M %p")

def gone(s):
    """What's left at every address: what was here and when it went, with nobody's name."""
    p = s["destroyed"]; from datetime import datetime; at = lambda k: day(datetime.fromisoformat(p[k]))
    rows = [("Destroyed", at("destroyed_at")), ("Exported", at("exported_at")), ("The agency confirmed its export", at("confirmed_at")), ("What was here", f"{p['records']:,} records about {p['patients']:,} patients")]
    body = Markup("<!doctype html>") + el("html", j(el("head", j(el("meta", charset="utf-8"), el("meta", name="viewport", content="width=device-width,initial-scale=1"), el("title", "This copy was destroyed"), *[el("link", rel="stylesheet", href=f"/static/{f}") for f in ("desk.css", "desk-more.css")])), el("body", el("main", d.panel("This copy was destroyed", d.stack(d.txt(f"{p['name']} left FAITH. Its records aren't here any more, and nobody can sign in."), d.rows(rows), d.field("The export's checksum", el("span", p["manifest_sha256"], cls="lv-mark")))), cls="lv-gone"))), lang="en")
    return str(body), 410, {"Clear-Site-Data": '"cache", "cookies", "storage"', "Cache-Control": "no-store"}          # a phone or computer that kept something for working offline drops it
def only_proof(app, s):
    """The proof's own colors and letters still load. Everything else answers with the proof, a file that isn't there too."""
    try: return app.send_static_file(request.view_args["filename"]) if request.endpoint == "static" else gone(s)
    except NotFound: return gone(s)
def ended(s):
    """The whole app for an agency that's gone."""
    app = Flask(__name__.rsplit(".", 2)[0]); app.before_request(lambda: only_proof(app, s)); return app

def routes(app, k):
    s = k.s; both = {"Founder", "Administrator"}; keeps = {r for r, v in access.RULES.items() if {"complaints", "incidents"} <= set(v) and r != "Part of FAITH"}
    k.live.add("LEV", path="", needs=[], only=both | keeps, find=None); k.live.made["LEV"].update(title="Leaving FAITH", area="Administration", edition="desktop", role="Founder or administrator", purpose="Take everything with you in plain files, check another copy against them, and then have this copy destroyed.", rule="This copy can't be destroyed until somebody at the agency has opened the export and confirmed it.")
    def over():
        if s.get("destroyed"): return only_proof(app, s)
    app.before_request_funcs.setdefault(None, []).insert(0, over)          # ahead of the sign-in, because there's no sign-in left

    @app.errorhandler(psycopg.OperationalError)
    def nothing_answers(e):
        """Somebody may have destroyed it from the command line while this was running."""
        now = settings.load(s["slug"])
        if now.get("destroyed"): s.clear(); s.update(now); return gone(s)
        if now.get("copy") != s.get("copy"): return "This copy of FAITH was cleared while it was running here. Stop FAITH and start it again.", 503, {"Content-Type": "text/plain; charset=utf-8"}
        raise e
    @app.errorhandler(psycopg.errors.InsufficientPrivilege)
    def locked(e):
        with db.connect(s) as c: shut = c.execute("select is_leaving() x").fetchone()["x"]
        if not shut: raise e
        said = "Nothing was saved. An export of everything is waiting, so nobody can change a record here."
        return (jsonify(error=said), 423) if request.is_json else k.back(said)

    def now_(c): return leave.current(c)
    def yours(name):
        """Whether this person's job opens what's in that file. The founder and the administrator get everything their job reads in FAITH, and the complaints, the incidents and the log go to whoever keeps private cases."""
        need = leave.takes(name); return all(k.may(x) for x in need) and (bool(need) or g.me["role"] in both)
    def file(l, name):
        """One file of this export, and only one the manifest names."""
        if not l or name not in {"README.txt", "manifest.csv", *(r["file"] for r in leave.manifest(l["folder"]))}: abort(404)
        return os.path.join(l["folder"], name)

    @k.screen("LEV", path=HERE)
    def leaving():
        with k.seen() as c:
            k.note(c, "read", "Leaving FAITH"); l = now_(c); made = c.execute("select name from person where person_id = %s", (l["made_by"],)).fetchone()["name"] if l else ""
        if not l and g.me["role"] not in both: return k.desk("LEV", d.panel("There's no export right now", d.txt("If the agency leaves FAITH, the complaints, the incidents and the log come to you here.")))
        if not l:
            return k.desk("LEV", d.wrap("fh-pile", d.cols(1.6, 1, d.panel("Take everything with you", d.stack(d.txt("FAITH writes every record to plain files that open in a spreadsheet, with a count and a checksum for each one. It takes a minute or two."), d.txt("From then on nobody can change a record here until you call it off, so the export stays complete."), d.do("Make the export", HERE + "/export", "primary"))),
                d.panel("What isn't in it", d.stack(d.txt("No password, sign-in, code or key, in any form."), d.txt("Nothing FAITH worked out. Another copy works it out again."))))))
        files = leave.manifest(l["folder"]) if os.path.isdir(l["folder"]) else []; got = leave.compared(l["folder"]); mine = g.me["person_id"] == g.me["signed_in"]; n = next((r["lines"] for r in files if r["file"] == "records/patients.csv"), 0); boss, admin = g.me["role"] == "Founder", g.me["role"] == "Administrator"; why = leave.stands_in_the_way(s)
        steps = d.wrap("lv-steps", d.panel("Where it stands", d.stack(
            d.row(d.sub("1. The export is made", f"{day(l['made_at'])}, by {made}"), d.tag("Done", "mint")),
            d.row(d.sub("2. Somebody at the agency opened it", day(l["opened_at"]) if l["opened_at"] else "They type the check word that's in README.txt"), d.tag("Done", "mint") if l["opened_at"] else d.tag("Waiting", "warn")),
            d.row(d.sub("3. It loaded somewhere else and matched", f"{many(len(got['files']), 'file')} compared" if got else "Good to have, and it isn't required"), d.tag("Every file matches", "mint") if got and got["same"] else d.tag("They don't match", "red") if got else d.tag("Not done yet", "")),
            d.row(d.sub("4. This copy is destroyed", "The founder does it, and it can't be undone"), d.tag("Not yet", "")))))
        confirm = "" if l["opened_at"] else d.panel("Confirm you have it", d.form(HERE + "/opened", d.txt("Open README.txt in the export and type its check word. That says the files are in your hands and they open."), d.say("word", "Check word", need=True, hint="Three short words with dashes"), save="I have it and it opens") if admin and mine else d.txt("An administrator at the agency does this, signed in as themselves."))
        end = d.panel("Destroy this copy", d.stack(d.note("Not yet", why + ".", "warn")) if why else d.form(HERE + "/destroy", d.txt(f"All {n:,} patients and everything about them go from here for good. The export and any copy you loaded stay."), d.say("name", "Type the agency's name", need=True, hint=s["name"]), save="Go on to the last question", tone="danger") if boss and mine else d.txt("The founder does this, signed in as himself."))
        kinds = [d.R(d.sub(r["what"], r["file"]), f"{r['lines']:,}", el("code", r["sha256"][:12], title=r["sha256"]), d.link("Open", f"{HERE}/file/{r['file']}", cls="cyan") if yours(r["file"]) else "The compliance lead's") for r in files if yours(r["file"]) or g.me["role"] in both]
        table = d.flush(many(len(kinds), 'file'), d.table(["What", "Lines", "Checksum", ""], kinds, empty="The folder isn't where it was", stacks=True), d.flex(d.btn("README.txt", f"{HERE}/file/README.txt"), d.btn("Get all of it" if all(yours(r["file"]) for r in files) else "Get all of yours", f"{HERE}/all.zip")))
        apart = d.note("Three kinds of file go to the compliance lead", "Complaints, incidents and the log aren't in your download, because your job doesn't open them in FAITH either. The compliance lead takes them from this same page. Make sure they have before you confirm.", "warn") if g.me["role"] in both and not all(yours(r["file"]) for r in files) else ""
        if g.me["role"] not in both: return k.desk("LEV", d.wrap("fh-pile", d.panel("The private files are yours to take", d.txt(f"The export was made {day(l['made_at'])}, by {made}. The administrator's download leaves these out. Take them before this copy is destroyed.")), table))
        if got:
            off = [r for r in got["files"] if not r["same"]]; rows = [d.R(r["file"], f"{r['lines']:,}", f"{r['theirs']:,}", d.tag("Same", "mint") if r["same"] else d.tag("Different", "red")) for r in off + [r for r in got["files"] if r["same"]]]
            beside = d.flush("Checked against another copy", j(d.wrap("pad", d.txt(f"{got['name']}, loaded {got['at'].replace('T', ' at ')} into an empty database. {many(len(got['files']) - len(off), 'file')} of {len(got['files'])} have the same count and the same checksum.")), d.table(["File", "In the export", "In the other copy", ""], rows, stacks=True)))
        else: beside = d.panel("Check it against another copy", d.stack(d.txt("This makes an empty agency, loads the export into it and compares every count and checksum. Whoever runs the computer types it."), el("pre", f"python3 -m faith.leave load {l['folder']} NEWNAME \"Agency name\"", cls="lv-line", tabindex="0")))
        return k.desk("LEV", d.wrap("fh-pile", d.cols(1.6, 1, steps, d.wrap("fh-pile", confirm, end)), apart, beside, table), actions=[d.btn("Call it off", open="off")], dialogs=[d.dialog("off", "Call it off", d.stack(d.txt("People can change records here again. The files stay where they are, and you'd make a new export to leave."), d.do("Call it off", HERE + "/off", "primary")))])

    @app.get(HERE + "/file/<path:name>")
    def lev_file(name):
        if g.me["role"] not in both | keeps or not (yours(name) or name in ("README.txt", "manifest.csv")): return k.refuse("A file of the export")
        with k.seen() as c: l = now_(c); p = file(l, name); k.note(c, "read", "Opened a file of the export", file=name)
        return send_file(p, as_attachment=name != "README.txt", download_name=os.path.basename(name), mimetype="text/plain" if name.endswith((".txt",)) else "text/csv")
    @app.get(HERE + "/all.zip")
    def lev_all():
        if g.me["role"] not in both | keeps: return k.refuse("The whole export")
        with k.seen() as c: l = now_(c); l or abort(404); k.note(c, "read", "Took the whole export")
        t = tempfile.TemporaryFile()
        with zipfile.ZipFile(t, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for n in ("README.txt", "manifest.csv", *(r["file"] for r in leave.manifest(l["folder"]) if yours(r["file"]))): z.write(os.path.join(l["folder"], n), n)
        t.seek(0); return send_file(t, as_attachment=True, download_name=f"{s['slug']}-{'export' if g.me['role'] in both else 'private-files'}.zip", mimetype="application/zip")

    @k.change(HERE + "/export", only=both)
    def lev_make():
        try: folder, files = leave.export(s, g.me["person_id"])
        except leave.No as e: return k.back(f"{e}.", to=HERE)
        return k.back(f"The export is made. {many(len(files), 'file')}.", to=HERE)
    @k.change(HERE + "/off", only=both)
    def lev_off():
        with k.seen() as c: n = c.execute("update leaving set stopped_at = now(), stopped_by = %s where stopped_at is null", (g.me["person_id"],)).rowcount; k.note(c, "changed", "Called off leaving")
        return k.back("Called off. People can change records here again." if n else "There was nothing to call off.", to=HERE)
    @k.change(HERE + "/opened", only={"Administrator"})
    def lev_opened():
        if g.me["person_id"] != g.me["signed_in"]: return k.back("Somebody at the agency confirms it, signed in as themselves.", to=HERE)
        with k.seen() as c:
            l = now_(c)
            if not l or l["opened_at"]: return k.back("There's nothing waiting to be confirmed.", to=HERE)
            if "-".join(request.form.get("word", "").lower().replace("-", " ").split()) != leave.word_in(l["folder"]): k.note(c, "refused", "Confirming the export with the wrong check word"); return k.back("That isn't the check word. It's near the top of README.txt.", to=HERE)
            try: c.execute("update leaving set opened_at = now(), opened_by = %s where leaving_id = %s", (g.me["person_id"], l["leaving_id"]))
            except psycopg.errors.RaiseException as e: c.rollback(); return k.back(str(e).splitlines()[0] + ".", to=HERE)
            k.note(c, "changed", "Opened the export and confirmed it")
        return k.back("Confirmed. The founder can destroy this copy now.", to=HERE)

    def last_question(name, wrong=""):
        return k.desk("LEV", d.wrap("fh-pile", d.panel(f"Destroy {s['name']}?", d.form(HERE + "/destroy/for-good", d.note(wrong, "Nothing was destroyed.", "red") if wrong else "", d.txt("This is the last question. It drops the database and both of its logins, and nobody can get them back."), d.say("password", "Your password", "password", need=True), save="Destroy it for good", tone="danger", name=name)), d.flex(d.btn("Go back without doing it", HERE))), title="Are you sure?", code=400 if wrong else 200)
    @k.change(HERE + "/destroy", only={"Founder"})
    def lev_destroy():
        """The first time it asks: the agency's name, typed out."""
        name = " ".join(request.form.get("name", "").split()); why = leave.stands_in_the_way(s) or ("" if name == s["name"] else "That isn't the agency's name") or ("" if g.me["person_id"] == g.me["signed_in"] else "Sign in as yourself first")
        return k.back(f"{why}. Nothing was destroyed.", to=HERE) if why else last_question(name)
    @k.change(HERE + "/destroy/for-good", only={"Founder"})
    def lev_for_good():
        """The second time: their own password, every time, however lately they gave it."""
        name = request.form.get("name", "")
        if g.me["person_id"] != g.me["signed_in"]: return k.back("Sign in as yourself first. Nothing was destroyed.", to=HERE)
        with db.connect(s) as c: p, wrong = k.matches(c, c.execute("select login from person where person_id = %s", (g.me["signed_in"],)).fetchone()["login"], request.form.get("password", ""))
        if not p: return last_question(name, wrong)
        try: leave.destroy(s, g.me["person_id"], name)
        except leave.No as e: return k.back(f"{e}. Nothing was destroyed.", to=HERE)
        return gone(s)
