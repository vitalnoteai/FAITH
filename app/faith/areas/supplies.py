"""Supplies (SPL): what a patient needs in the home, who asked, whether it's ordered, and whether it came.

Nobody drew this page, and until it was built FAITH could watch a supply order and nobody could make one. A clinician, a manager or intake asks.
The supply desk orders. Somebody says when it came. FAITH isn't connected to any supplier, so an order here goes to a stand-in."""
import re
import psycopg
from flask import g, request
from psycopg.types.json import Jsonb
from .. import store
from ..engine.lines import many
from ..ui import desk as d
from ..ui.html import el, j
from ..words import short_day
from .episodes import a_day
from .growth import new

USUAL = ("Dressings, 2 weeks", "Pouches, 2 weeks", "Catheter kits, 2", "Suction and tube supplies", "IV or injection supplies", "Home oxygen set-up", "Scale", "Gloves and gauze")
SUPPLIER = "Marlow Home Supply (made up)"
STATE = {"asked": ("Not ordered yet", "warn"), "on the way": ("On the way", "cyan"), "missing": ("Not here, and it's needed", "red"), "there": ("In the home", "mint")}
SHOW = {"open": "Needs something", "way": "On the way", "there": "In the home"}

def routes(app, k):
    def heads(c, pids): return {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list(pids),))}
    def desk_(): return g.me["role"] in ("Supply clerk", "Founder")
    def words_(name, n=200): return re.sub(r"\s+", " ", request.form.get(name, "")).strip()[:n]

    @new(k, app, "SPL", "/operations/supplies", ["supply-need"], "Supplies", "What each patient needs in the home, whether it's ordered, and whether it came.", "Asking isn't ordering, and ordered isn't delivered. Each one is its own step with its own name and day.", area="Operations", role="Supply clerk")
    def supplies():
        k.fresh(); a = request.args; show = a.get("show") if a.get("show") in SHOW else "open"; pid = a.get("for") or None
        with k.seen() as c:
            now = k.now(c); today = now.date().isoformat(); l = [r["body"] | {"key": r["key"]} for r in store.worked(c, "supply-need", pid)]; names = k.names(c)
            if pid and not store.get(c, "patients", pid): return k.refuse("That patient", pid, 404)
            H = heads(c, {b["patient"] for b in l} | ({pid} if pid else set())); mine = []
            if not pid and k.may_write("supplies") and not desk_(): mine = c.execute("select patient_id, (body->>'last') || ', ' || (body->>'first') n from record where source = 'patients' and body->>'status' = 'Active' order by 2 limit 400").fetchall()
            k.note(c, "read", "Supplies", pid, open=sum(b["state"] in ("asked", "missing") for b in l))
        group = {"open": ("asked", "missing"), "way": ("on the way",), "there": ("there",)}; pick = {x: sorted((b for b in l if b["state"] in s), key=lambda b: (b["needed_by"] or "9999", b["patient"], b["key"]), reverse=x == "there") for x, s in group.items()}; n = lambda s: sum(b["state"] == s for b in l)
        can = desk_() and k.may_write("supplies"); Q = lambda s: f"/operations/supplies?show={s}" + (f"&for={pid}" if pid else ""); dialogs = []
        def act(i, b):
            may = k.may_write("supplies") and k.may("supplies")
            if b["state"] == "there" or not may: return ""
            x = f"s{i}"; out = []
            if b["state"] == "asked" and can:
                dialogs.append(d.dialog(x + "o", f"Order the {b['item'][:1].lower() + b['item'][1:]}", d.form("/operations/supplies/order", d.say("supplier", "Who brings it", value=SUPPLIER, need=True), d.say("needed_by", "Needed in the home by", "date", b["needed_by"] or "", need=True, min=today), d.note("A stand-in takes this order", "FAITH isn't connected to a supplier, so nothing real is bought.", "cyan"), save="Place the order", key=b["key"]))); out.append(d.btn("Order it", tone="primary", open=x + "o"))
            if b["state"] != "asked":
                dialogs.append(d.dialog(x + "c", "Write down that it came", d.form("/operations/supplies/came", d.say("day", "Day it came", "date", today, need=True, min=b["ordered"], max=today), d.say("said", "Who says so", need=True, hint="Who saw it in the home, or the delivery slip's number"), save="It came", key=b["key"]))); out.append(d.btn("It came", tone="primary" if b["state"] == "missing" else "", open=x + "c"))
            dialogs.append(d.dialog(x + "n", "It isn't needed any more", d.form("/operations/supplies/drop", d.say("why", "Why not", rows=2, need=True), save="Take it off", key=b["key"]))); out.append(d.btn("Not needed", open=x + "n"))
            return d.flex(*out)
        rows = [[d.sub(H.get(b["patient"], b["patient"]), b["patient"]), d.sub(b["item"], b["why"] or b["supplier"] or ""), d.sub(short_day(b["needed_by"]) if b["needed_by"] else "No day set", f"Visit on {short_day(b['visit_date'])}" if b["visit_date"] else "No visit waits on it"),
            d.sub(f"Came {short_day(b['arrived'])}" if b["arrived"] else f"Ordered {short_day(b['ordered'])}" if b["ordered"] else f"Asked {short_day(b['asked'])}", names.get(b["asked_by"], "") if b["asked_by"] else ""), d.tag(*STATE[b["state"]]), act(i, b)] for i, b in enumerate(pick[show][:60])]
        ask = ""
        if k.may_write("supplies"):
            ask = d.dialog("ask", "Ask for supplies", d.form("/operations/supplies/ask", *([d.txt(f"For {H.get(pid, pid)}")] if pid else [d.say("patient", "Patient", options=[("", "Choose")] + [(r["patient_id"], r["n"]) for r in mine], need=True)] if mine else [d.say("patient", "Patient number", need=True, hint="It starts with MU")]),
                d.say("item", "What's needed", need=True, list="usual"), d.say("needed_by", "Needed in the home by", "date", need=True, min=today), d.say("why", "What it's for", rows=2, need=True, hint="The supply desk reads this. Say which visit needs it, and leave out what they don't need to know"), save="Ask the supply desk", **({"patient": pid} if pid else {})), el("datalist", *[el("option", value=x) for x in USUAL], id="usual"))
        table = d.flush(SHOW[show], d.table(["Patient", "What", "Needed by", "Where it stands", "", ""], rows, empty={"open": "Everything asked for is ordered, and everything due is in the home.", "way": "Nothing is on the way.", "there": "Nothing has come yet."}[show]), many(len(pick[show]), "item") if len(pick[show]) <= 60 else f"The first 60 of {len(pick[show])}")
        return k.desk("SPL", j(d.stats(("Not ordered yet", str(n("asked")), "Somebody asked", "warn" if n("asked") else "mint", Q("open")), ("Needed and not here", str(n("missing")), "The day it was needed has come", "red" if n("missing") else "mint", Q("open")), ("On the way", str(n("on the way")), "Ordered, not needed yet", "", Q("way")), ("In the home", str(n("there")), "Somebody wrote down that it came", "mint", Q("there"))), table), title="Supplies",
            actions=[d.btn("Open the chart", f"/patients/{pid}") if pid and k.may("visits") else "", d.btn("Ask for supplies", tone="primary", open="ask") if ask else ""], ctx=dict(patientId=pid) if pid else {}, dialogs=[ask, *dialogs] if ask else dialogs)

    @k.change("/operations/supplies/ask", writes="supplies")
    def ask_for():
        k.fresh()
        pid, item, why = words_("patient", 20).upper(), words_("item", 120), words_("why", 400); day = a_day(request.form.get("needed_by")); to = f"/operations/supplies?for={pid}"
        if not item or not why: return k.back("Say what's needed and what it's for. Nothing was asked for.", again=True)
        with k.seen() as c:
            now = k.now(c); p = store.get(c, "patients", pid)
            if not p: return k.refuse("That patient", pid, 404)
            if not day or day < now.date(): return k.back("Pick the day it's needed by, today or later. Nothing was asked for.", again=True)
            same = next((r["body"] for r in store.worked(c, "supply-need", pid) if r["body"]["item"].lower() == item.lower() and not r["body"]["arrived"]), None)
            if same: return k.back(f"The {item[:1].lower() + item[1:]} {'was already ordered ' + short_day(same['ordered']) if same.get('ordered') else 'was already asked for'} and hasn't come yet. Nothing was added.", to=to)
            key = store.new_key("supplies", pid)
            try:
                with c.transaction(): store.put(c, "supplies", key, dict(patient_id=pid, item=item, why=why, needed_by=day.isoformat(), asked=now.isoformat()[:16], asked_by=g.me["person_id"], ordered=None, supplier=None, arrived=None, made_up=True), pid, p.get("branch"), why="Asked for supplies")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("Supplies for a patient who isn't yours", pid)
            k.note(c, "changed", "Asked for supplies", pid, item=item)
        return k.back("The supply desk has it. It isn't ordered yet.", to=to)

    def one(c):
        key = request.form.get("key", ""); c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("supply " + key,)); x = store.get(c, "supplies", key); return key, x

    @k.change("/operations/supplies/order", writes="supplies", only={"Supply clerk", "Founder"})
    def order_it():
        with k.seen() as c:
            key, x = one(c); now = k.now(c); day = a_day(request.form.get("needed_by")); who = words_("supplier", 120)
            if not x: return k.refuse("A supply order", None, 404)
            if x.get("ordered"): return k.back(f"It was already ordered {short_day(x['ordered'])}. Nothing was ordered twice.")
            if x.get("dropped"): return k.back("Somebody said it isn't needed any more. Nothing was ordered.")
            if not who or not day or day < now.date(): return k.back("Say who brings it and the day it's needed by. Nothing was ordered.", again=True)
            if not c.execute("select fresh from outside_once('supplier', %s, %s)", (key, Jsonb(dict(item=x["item"], supplier=who, needed_by=day.isoformat())))).fetchone()["fresh"]: return k.back("It was already ordered. Nothing was ordered twice.")
            store.put(c, "supplies", key, dict(ordered=now.date().isoformat(), ordered_by=g.me["person_id"], supplier=who, needed_by=day.isoformat()), x["patient_id"], why="Ordered supplies"); k.note(c, "changed", "Ordered supplies", x["patient_id"], item=x["item"])
        return k.back(f"Ordered from {who.replace(' (made up)', '')} for {short_day(day.isoformat())}. It's a stand-in, so nothing real was bought.")

    @k.change("/operations/supplies/came", writes="supplies")
    def it_came():
        with k.seen() as c:
            key, x = one(c); now = k.now(c); day = a_day(request.form.get("day")); said = words_("said")
            if not x: return k.refuse("A supply order", None, 404)
            if x.get("arrived"): return k.back(f"It's already written down that it came {short_day(x['arrived'])}.")
            if not x.get("ordered"): return k.back("Nobody has ordered it yet, so it can't have come.")
            if not said or not day or not x["ordered"] <= day.isoformat() <= now.date().isoformat(): return k.back("Write down the day it came and who says so. Nothing was saved.", again=True)
            try:
                with c.transaction(): store.put(c, "supplies", key, dict(arrived=day.isoformat(), came_says=said, came_by=g.me["person_id"], came_at=now.isoformat()[:16]), x["patient_id"], why="Supplies came")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("Supplies for a patient who isn't yours", x["patient_id"])
            k.note(c, "changed", "Supplies came", x["patient_id"], item=x["item"])
        return k.back("Written down. The next visit's page shows it's there.")

    @k.change("/operations/supplies/drop", writes="supplies")
    def not_needed():
        why = words_("why", 300)
        if len(why) < 4: return k.back("Say why it isn't needed. Nothing was changed.", again=True)
        with k.seen() as c:
            key, x = one(c); now = k.now(c)
            if not x: return k.refuse("A supply order", None, 404)
            if x.get("arrived") or x.get("dropped"): return k.back("It's already settled.")
            try:
                with c.transaction(): store.put(c, "supplies", key, dict(dropped=now.isoformat()[:16], dropped_by=g.me["person_id"], dropped_why=why), x["patient_id"], why="Supplies not needed")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("Supplies for a patient who isn't yours", x["patient_id"])
            k.note(c, "changed", "Supplies not needed", x["patient_id"], item=x["item"])
        return k.back("Taken off the list, with your reason." + (" It was already ordered, so call the supplier to stop it." if x.get("ordered") else ""))
