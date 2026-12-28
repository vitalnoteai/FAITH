"""A visit at a desk. EV01 to EV05 and ADP1 to ADP4 run in the browser, on the same rules and the same words as the phone (static/desk, static/field),
so this page only sends the frame. CL05, CL08, CL09 and CL10 are the chart's own pages about a visit: an assessment somebody else reviews, a draft
with something unsettled in it, a signed note beside what FAITH sees, and a correction to a signed note. FAITH never picks a score or a side."""
import json, re, uuid
from flask import g, redirect, request
from .. import field, people, store, words
from ..engine.visits import ITEM, SCORE
from ..kernel import FIELD_ROLES
from ..rules.library import NoRule, read
from ..ui import desk as d, flow
from ..ui.html import Markup, el, j

MAKES = {r for r in field.DISC if r != "AIDE"}          # aides chart on the phone, and their page isn't this one
EV = ["EV01", "EV02", "EV03", "EV04", "EV05"]; ADP = {"ADP1": "dictate", "ADP2": "sections", "ADP3": "questions", "ADP4": "review"}
MOVES = ("roll_left_right", "lying_to_sitting", "sit_to_stand", "chair_transfer", "toilet_transfer", "walk_10_feet", "walk_50_feet"); SELF = ("eating", "oral_hygiene", "toileting_hygiene")
PARTS = "|".join(re.escape(x) for x in field.NAMES.values())

def mine(c, ctx=None):
    """The visit a menu means: this patient's, or the one going on, or the next one today, or the last one with a note still to finish."""
    me, pid = g.me["person_id"], (ctx or {}).get("patientId"); now = c.execute("select now_at from agency_clock").fetchone()["now_at"]; day = now.date().isoformat()
    if (v := (ctx or {}).get("visitId")) and (b := store.get(c, "visits", v)) and b["staff_id"] == me: return v
    today = [r for r in people.on_day(c, now.date(), me) if not pid or r["patient_id"] == pid]
    for test in (lambda b: b.get("arrived") and not b.get("left"), lambda b: b["status"] == "scheduled", lambda b: True):
        if got := next((r["record_key"] for r in today if test(r["body"])), None): return got
    if pid: old = [(r["body"]["date"], r["key"]) for r in store.find(c, "visits", pid) if r["body"].get("staff_id") == me and r["body"]["date"] <= day]
    else: old = [(b["date"], r["visit"]) for r in c.execute("select visit from my_notes()") if (b := store.get(c, "visits", r["visit"])) and b["date"] <= day]
    return max(old)[1] if old else None

def label(t): return d.wrap("small muted capsline", t)
def box(*kids, tone=""): return d.wrap("inbox " + tone, *kids)
def bar(a, b): return d.wrap("barline", a, b)
def path(names, now): return d.wrap("pathline", (el("div", n, cls="mint" if i < now else "cyan" if i == now else "muted") for i, n in enumerate(names)))
def big(t): return d.wrap("big tightline", t)
def dated(s): return words.short_day(str(s)[:10]) if s else ""
def clock(s): s = str(s or ""); return f"{int(s[11:13]) % 12 or 12}:{s[14:16]} {'AM' if int(s[11:13]) < 12 else 'PM'}" if len(s) > 15 else ""
def stamp(s): return ", ".join(x for x in (dated(s), clock(s)) if x)

def band(head, pid, line, *tags):
    n = f"{head['first']} {head['last']}"; return d.wrap("visitband", d.flex(d.wrap("monogram", "".join(x[0] for x in n.split()[:2])), d.sub(n, line)), d.flex(d.txt(tags[0]), *tags[1:]))

def chunks(text):
    """A signed note, cut at its own headings. Old notes without any come back whole."""
    out, name, at = [], None, 0
    for m in re.finditer(rf"(?:(?<=\s)|^)({PARTS}): ", text or ""):
        if text[at:m.start()].strip(): out.append((name, text[at:m.start()].strip()))
        name, at = m[1], m.end()
    return out + [(name, (text or "")[at:].strip())] if (text or "")[at:].strip() else out

def folder(k, c, pid):
    """What CL05 to CL10 share: the patient, everyone's names, and what doesn't agree."""
    return store.get(c, "patients", pid), k.names(c), store.worked(c, "mismatch-visit", pid)
def said(names, sid, role): return f"{names.get(sid, 'Someone')}, {role}" if sid else "Not recorded"
def voices(b):
    """The two sides of something that doesn't agree, in the chart's own words."""
    return [v for v in b["four_voices"].values() if v.get("says")]

def note_receipt(versions, doc):
    """Use the same version and signature evidence on the note and its work list."""
    heads = versions["heads"]
    if len(heads) > 1:
        return "Multiple versions", "Compare the versions from each device. Choose which to use before editing or signing.", "Compare versions", "ADP4"
    ver = heads[0] if heads else {}
    if ver.get("signed_by"):
        state = ver.get("chart_state")
        if state == "arrived": return "In the chart", "The chart received the signed note. Any correction needs a new signature.", "View chart note", "CL09"
        if state == "stuck": return "Delivery failed", (ver.get("proof_of_arrival") or {}).get("why") or "Open the signed note and retry delivery.", "Review delivery", "ADP4"
        if state == "sent": return "Sent to chart", "The chart has not confirmed receipt yet.", "Check receipt", "ADP4"
        if ver.get("route") == "side by side": return "Chart transfer pending", "Copy each section into the chart and confirm each one after placing it.", "Transfer sections", "ADP4"
        return "Delivery pending", "The note is signed. Check for confirmation from the chart.", "Check receipt", "ADP4"
    if doc:
        if doc.get("attested"): return "Author attestation", "The author signed a statement for this unsigned entry.", "View chart note", "CL09"
        if doc.get("signed_time") or doc.get("signed_at"): return "Signed chart note", "Review the original and any corrections in the chart.", "View chart note", "CL09"
        return "Unsigned chart note", "Only the author can attest to this entry.", "Review unsigned note", "CL09"


def note_step(visit, versions, note, doc, started, scores):
    """The first action for this visit. Only the signing workflow can approve a signature."""
    if result := note_receipt(versions, doc): return result
    if not visit.get("arrived"): return "Arrival missing", "Record the actual arrival time before signing.", "Review arrival", "EV01"
    if not started: return "No draft yet", "Type or dictate what happened during this visit.", "Start note", "ADP1"
    if note["unsorted"]: return "Choose a section", "Review each unplaced entry. Choose its section or leave it out of the draft.", "Place entries", "ADP3"
    if q := next((q for q in note["questions"] if q["kind"] in field.adapt.MUST), None):
        return "Answer required", q["question"], "Answer questions", "ADP3"
    if visit["visit_type"] in field.SCORED and not scores: return "Assessment incomplete", "Enter the function scores before signing.", "Enter scores", "EV03"
    if any(item["kind"] == "open" for item in note["left"]): return "Review sections", "Open every unread or changed section and check it against your entries.", "Review sections", "ADP4"
    return "Unsigned draft", "Check the complete note and any remaining prompts before you sign.", "Review and sign", "ADP4"

def sent_questions(messages, sender):
    """A reply, acknowledgement and refusal mean different things. None closes the clinical work."""
    answers = {}
    for message in sorted(messages, key=lambda m: m.get("made_at") or ""):
        about = message.get("about") or {}
        if about.get("answers"): answers[about["answers"]] = message
    for message in sorted(messages, key=lambda m: m.get("made_at") or "", reverse=True):
        about = message.get("about") or {}
        if about.get("sent_by") != sender or about.get("answers"): continue
        reply = answers.get(message.get("message_id"))
        status = ("Declined" if reply["about"].get("kind") == "Can't take it" else "Replied") if reply else "Acknowledged" if message.get("acknowledged_at") else "Waiting for acknowledgement"
        yield message, status, reply

def ask_form(pid, mates, kind, visit="", question="", save="Send the question", pick=None, hint=None):
    """A question to one person on this care. It stays with whoever asked until they take it."""
    return d.form(f"/patients/{pid}/ask", d.say("to", "Send to", options=[(m["id"] or "", f"{m['name']}, {m['role']}" if m["id"] else m["name"]) for m in mates], value=pick or ""), d.say("words", "Your question", rows=3, value=question, need=True, hint=hint), d.say("due", "Reply by (optional)", kind="time"), save=save, kind=kind, visit=visit)

def routes(app, k):
    def urls(vid, pid):
        out = {s: k.url(s, id=vid, patientId=pid) for s in EV + list(ADP)}; doc = None
        with k.seen() as c:
            documents = field.in_order([r for r in store.find(c, "documents", pid) if r["body"].get("visit_id") == vid])
            if documents: doc = documents[-1]["key"]
        out.update(CL09=k.url("CL09", encounterId=vid), CL01=k.url("CL01", patientId=pid), PLAN=k.url("CL04", patientId=pid) or k.url("CL01", patientId=pid), HOME="/", CL10=k.url("CL10", noteId=doc, patientId=pid) if doc else None); return {s: u for s, u in out.items() if u}

    def frame(sid, vid):
        """The empty frame. The browser asks for this one visit and draws it."""
        with k.seen() as c:
            v = store.get(c, "visits", vid)
            if not v: return k.refuse("A visit", code=404)
            if v["staff_id"] != g.me["person_id"]: u = k.url("CL09", encounterId=vid); return redirect(u) if u else k.refuse("Someone else's visit", v["patient_id"])
            k.note(c, "read", "A visit, at a desk", v["patient_id"])
        kit = flow if sid in ADP else d; kinds = flow.EXTRA if sid in ADP else ["grid", "activity", "file", "edit", "check", "arrow", "chevron", "clock", "lock", "close", "chart", "users", "mic", "alert"]
        icons = {n: str(kit.icon(n)) for n in kinds}; body = el("div", el("div", el("p", "Opening the visit.", cls="muted", role="status"), id="work", cls="stack" if sid in ADP else "ev ev-group", data_visit=vid, data_screen=sid, data_urls=json.dumps(urls(vid, v["patient_id"]))),
            el("script", Markup(json.dumps(icons).replace("<", "\\u003c")), id="icons", type="application/json"), el("script", "", type="module", src=f"/static/desk/{'adp' if sid in ADP else 'ev'}.js"))
        sheet = el("dialog", id="sheet", cls="modal" if sid in ADP else None, aria_label="More")
        return (k.flow if sid in ADP else k.desk)(sid, body, ctx=dict(patientId=v["patient_id"], id=vid), dialogs=[sheet], **({} if sid in ADP else dict(custom=True)))

    pick = lambda name: lambda c, ctx: {name: v} if (v := mine(c, ctx)) else None
    for s in EV: k.screen(s, only=MAKES, find=pick("id"))(lambda id, s=s: frame(s, id))
    for s, p in ADP.items(): k.screen(s, only=MAKES, path=f"/encounters/:id/adapt/{p}", find=pick("id"))(lambda id, s=s: frame(s, id))

    @k.change("/patients/<pid>/ask", writes="message")
    def ask_about(pid):
        f = request.form
        try:
            with k.seen() as c: x = field.Folder(k, c, pid, field.k_me()); got = field.ask_someone(x, dict(to=f.get("to") or None, words=f.get("words"), kind=f.get("kind"), visit=f.get("visit") or None, due=clock("2000-01-01T" + f["due"]) if f.get("due") else None), k.now(c).isoformat()[:19], "D" + uuid.uuid4().hex)
        except field.No as n: return k.back(str(n))
        return k.back(f"Sent to {got['to']}. You remain responsible until they accept.")

    # CL05
    def assessment(c, ctx):
        pid = ctx.get("patientId") or g.me.get("last_patient"); off = {r["body"]["record"][1] if r["body"].get("record") else r["key"].rsplit("-", 2)[0] for r in store.worked(c, "mismatch-visit", pid) if r["body"]["flag"] == "scores_contradict"} if pid else set()
        l = sorted(((r["key"] in off or any(r["key"] in o for o in off), r["body"]["completed"], r["key"]) for r in store.find(c, "assessments", pid)), reverse=True) if pid else []; return dict(assessmentId=l[0][2]) if l else None

    @k.screen("CL05", needs=["assessments"], find=assessment)
    def oasis(assessmentId):
        k.fresh()
        with k.seen() as c:
            a = store.get(c, "assessments", assessmentId)
            if not a: return k.refuse("An assessment", code=404)
            pid = a["patient_id"]; head, names, odd = folder(k, c, pid); all_ = [r for r in odd if r["key"].startswith(assessmentId + "-")]; v = next((r for r in store.find(c, "visits", pid) if r["body"].get("assessment_id") == assessmentId), None); mates = field.team(c, people.record_rows(c, pid), names)
            meds = store.find(c, "medicines", pid) if k.may("medicines") else None; ref = store.find(c, "referrals", pid) if k.may("referrals") else []; asked = [r for r in store.find(c, "message", pid) if (r["body"].get("about") or {}).get("kind") == "OASIS review"]; k.note(c, "read", "An assessment", pid, assessment=assessmentId)
            try: form = field.instrument(dict(date=a["completed"]), read(c))[0]
            except NoRule: form = None
        who = said(names, a["staff_id"], a["role"]); clash = [r["body"] for r in all_ if r["body"]["flag"] == "scores_contradict"]; wrong = next((r["body"] for r in all_ if r["body"]["flag"] == "wrong_person_did_assessment"), None); scores = a.get("function_scores") or {}
        def group(items): n = [b for b in clash if b["item"] in items]; return d.tag(f"Clarify {len(n)}" if len(n) > 1 else "Clarify", "warn") if n else d.tag("Agrees", "mint") if any(i in scores for i in items) else d.tag("Not scored")
        lists = [[m["body"].get(f) for f in ("on_hospital_list", "on_office_list", "in_the_home")] for m in meds or []]; apart = sum(len({x for x in l if x is not None}) > 1 or bool(l[2] and m["body"].get("home_apart")) for l, m in zip(lists, meds or []))
        checks = [("Who completed it", d.tag("Can't be this license", "red") if wrong else d.tag("License allows it", "mint"), "who"), ("Visit date", d.tag("Matched", "mint") if v and v["body"]["date"] == a["completed"] else d.tag("No visit that day", "warn") if v else d.tag("No visit linked", "warn"), "date"),
                  ("Form", d.tag(a.get("instrument") or "Not recorded", "mint" if form and a.get("instrument") == form else "warn"), "form"), ("Mobility", group(MOVES), "moves"), ("Self-care", group(SELF), "self"), ("Medicine lists", d.tag("Not open to you") if meds is None else d.tag("None in the chart") if not meds else d.tag(f"{apart} differ", "warn") if apart else d.tag("Agree", "mint"), "meds")]
        sel = next((b for b in clash if b["item"] == request.args.get("item")), clash[0] if clash else None); here = f"/assessments/{assessmentId}/review"; mate = next((m for m in mates if m["id"] == a["staff_id"]), None)
        if sel:
            me_, other = voices(sel)[0], next((x for x in voices(sel)[1:]), None); n = clash.index(sel) + 1
            right = d.panel(f"{ITEM[sel['item']]} / current function", d.stack(label(f"Assessor's entry · {dated(a['completed'])}"), box(me_["says"]), label(f"{other['from']} · {dated(other['at'])}") if other else "", box(f"“{other['says']}”") if other else "", d.note("Different visit, same week", "These may describe different situations. Neither one decides the score by itself.", "warn"),
                ask_form(pid, [mate] if mate else mates, "OASIS review", v["key"] if v else "", f"For {ITEM[sel['item']].lower()}, what did you see, and on which day?", f"Ask {names.get(a['staff_id'], 'the assessor')}") if k.may_write("message") else "", d.txt("The assessor picks the score and writes down what supports it.")), d.flex(*(d.link(ITEM[b["item"]], f"{here}?item={b['item']}") for b in clash if b is not sel), f"{n} of {len(clash)} question{'s' * (len(clash) > 1)}"))
        else: right = d.panel("Function scores", d.stack(d.note("The wrong license finished this", wrong["sentence"] + " " + wrong["closes_with"] + ".", "red") if wrong else "", d.rows([(ITEM[i], f"{scores[i]} · {SCORE[scores[i]]}" if isinstance(scores[i], int) else field.NOT_TRIED.get(str(scores[i]), "Not scored")) for i in ITEM if i in scores]) or d.txt("No function scores are in this assessment."), "" if wrong else d.note("Nothing anyone wrote that week differs", "FAITH read the notes from the seven days around it.", "mint")), f"Total {a['function_total']}" if a.get("function_total") else "")
        body = j(band(head, pid, f"{pid} · Episode {a['episode']}", who, d.tag(a["reason_name"], "cyan"), d.tag(a.get("medicare_reply") or "Not sent", "violet")), d.cols(1.05, 1.5, j(d.flush("Review items", d.table(["Area", "Source check"], [[n, t] for n, t, _ in checks]), "What FAITH compared"), d.note("Form in force", f"{form} is the form for an assessment finished on {dated(a['completed'])}." if form else "FAITH has no form on file for this date, so checks that depend on the form are held.", "cyan" if form else "warn")), right))
        past = d.dialog("asked", "Questions asked", d.stack(*[d.row(d.sub(m["body"]["words"], f"{(m['body']['about'] or {}).get('sent_by_name', '')} to {m['body']['to'].get('name')} · {stamp(m['body']['made_at'])}"), d.tag("Taken" if m["body"].get("acknowledged_at") else "Waiting", "mint" if m["body"].get("acknowledged_at") else "warn")) for m in asked] or [d.txt("Nobody has asked about this assessment.")]))
        ask = d.dialog("ask", "Ask the assessor", ask_form(pid, [mate] if mate else mates, "OASIS review", v["key"] if v else "", "", "Send the question")) if k.may_write("message") else ""
        return k.desk("CL05", body, actions=[d.btn("Open source", k.url("CL09", encounterId=v["key"])) if v and k.may_open("CL09") else d.btn("Open source", f"/patients/{pid}?tab=records&show=assessments"), d.btn("History", open="asked")] + ([d.btn("Ask assessor", open="ask", tone="primary")] if ask else []), ctx=dict(patientId=pid, visitId=v["key"] if v else None), dialogs=[past, ask])

    # CL08
    @k.screen("CL08", only=MAKES, find=lambda c, ctx: dict(visitId=v) if (v := mine(c, ctx)) else None)
    def draft_page(visitId):
        k.fresh()
        with k.seen() as c:
            try: x = field.Visit(k, c, visitId)
            except field.No:
                if (v := store.get(c, "visits", visitId)) and (u := k.url("CL09", encounterId=visitId)): return redirect(u)
                return k.refuse("A visit's draft", code=404)
            pid = x.pid; head, names, odd = folder(k, c, pid); ver = x.vs["heads"][0] if x.vs["heads"] else None; ents = field.words_of(ver, x.rows) if ver else [dict(n=i + 1, text=y["body"]["words"], how=y["body"]["how"], at=y["body"]["entered_at"]) for i, y in enumerate(r for r in x.rows if r["source"] == "visit-entry")]
            note = x.note(ver) if ver else field.adapt.draft(ents, {}, x.ask()); k.note(c, "read", "A visit's draft", pid); mates = [m for m in field.team(c, people.record_rows(c, pid), names) if m["id"] != g.me["person_id"]]; sent = [r["body"] for r in store.find(c, "message", pid) if (r["body"].get("about") or {}).get("visit") == visitId]
            docs = field.in_order([r for r in store.find(c, "documents", pid) if r["body"].get("visit_id") == visitId]) if (not ver and not ents) or (ver or {}).get("signed_by") else []
            doc = docs[-1]["body"] if docs else None
            if doc and not ver and k.may("visit-entries"): ents = (store.get(c, "visit-entries", visitId) or {}).get("entries") or []
            orders = sorted((r["body"] for r in store.find(c, "orders", pid)), key=lambda o: o.get("taken") or "", reverse=True) if k.may("orders") else []
        v, me = x.v, f"{g.me['name']}, {g.me['role']}"
        multiple = len(x.vs["heads"]) > 1
        signed = (ver or {}).get("signed_at") or (doc or {}).get("signed_time") or (doc or {}).get("signed_at")
        started = bool(ents or any(s["answer"] for s in note["sections"]))
        title, why, action, dest = note_step(v, x.vs, note, doc, started, x.scores())
        url = k.url("CL09", encounterId=visitId) if dest == "CL09" else k.url(dest, id=visitId)
        review = k.url("ADP4", id=visitId) if ver and dest not in ("ADP4", "CL09") else None
        draft = not (multiple or signed or doc)
        here = [r["body"] for r in odd if r["body"].get("visit") == visitId and r["body"]["state"] == "open"]
        how = dict(type="Typed", tap="Selected", dictate="Dictated")
        parts = chunks(doc.get("text")) if doc else [(field.NAMES[s], t) for s, t in field.written(note, x.ask())]
        if multiple:
            left = d.panel("Visit note", d.note("Versions need review", "The versions stay separate until you choose one.", "warn"))
        else:
            left = d.panel(f"{words.DISCIPLINE.get(v['discipline'], 'Visit')} note", d.stack(
                *[box(d.stack(label(n or "Note"), d.txt(t, ""))) for n, t in parts],
                *[box(d.sub("Needs a section", u["text"]), tone="warn") for u in note["unsorted"] if draft],
                *[box(d.sub("Conflicting readings", " / ".join(l["text"] for l in t["lines"])), tone="warn") for t in note["two"] if draft],
                *[box(d.sub(f"Carried forward from {dated(l.get('first_dated'))}" if l.get("first_dated") else "Carried forward", l["text"]), tone="warn") for l in note["lines"] if draft and l["origin"] == "carried"],
                d.txt("No visit note entered yet." if not started else "No text is included in the note yet.") if not parts and not note["unsorted"] and not note["two"] else ""),
                d.tag("Corrected" if (doc or {}).get("correction_reason") else "Signed" if signed else "Unsigned", "mint" if signed else "warn"))
        can_ask = k.may_write("message") and bool(mates)
        primary = d.btn(action, url, "primary") if url else d.txt("You do not have access to this note.")
        required = sum(item["n"] for item in note["left"] if item["kind"] != "open")
        right = d.panel("Next step", d.stack(big(title), d.txt(why), primary,
            d.rows([("Required answers or placements", str(required)), ("Sections opened", f"{sum(bool(s['opened']) for s in note['sections'])} of {len(note['sections'])}")]) if draft and started else "",
            *[d.note("Chart discrepancy", issue["sentence"], "warn") for issue in here],
            d.btn("View orders", open="order") if orders else "", d.btn("Ask the care team", open="ask") if can_ask else ""))
        dialogs = []
        actions = []
        if ents and not multiple:
            dialogs.append(d.dialog("originals", "Original entries", d.stack(*[box(d.stack(d.txt(f"{how.get(e['how'], 'Entered')} {stamp(e['at'])}"), e["text"])) for e in ents])))
            actions.append(d.btn("Original entries", open="originals"))
        if review: actions.append(d.btn("Review draft", review))
        if orders: dialogs.append(d.dialog("order", "Orders in this chart", d.stack(*[d.row(d.sub(o["kind"], o.get("text") or ""), dated(o.get("taken"))) for o in orders])))
        if can_ask:
            question = here[0]["sentence"] if here else why if title == "Answer required" else ""
            dialogs.append(d.dialog("ask", "Ask the care team", ask_form(pid, mates, "A question about a visit", visitId, question, hint="You remain responsible until someone accepts. Sending a question does not change the note.")))
        follow = []
        for m, status, reply in sent_questions(sent, g.me["person_id"]):
            to = m["to"].get("name") or m["to"].get("seat") or "Care team"
            due = (m.get("about") or {}).get("due")
            follow.append(box(d.stack(bar(d.sub(to, stamp(m.get("made_at")) + (f" · Due {due}" if due else "")), d.tag(status, "warn" if status in ("Declined", "Waiting for acknowledgement") else "cyan")),
                m["words"], d.sub(f"Reply · {stamp(reply.get('made_at'))}", reply["words"]) if reply else "",
                d.txt("Ask another team member. This still needs your follow-up.") if status == "Declined" else "")))
        state = "Multiple versions" if multiple else f"Signed {stamp(signed)}" if signed else "Attested" if (doc or {}).get("attested") else "Unsigned"
        body = j(band(head, pid, f"{pid} · {dated(v['date'])}", f"{me} · {words.VISIT.get(v['visit_type'], 'Visit')}", d.tag(state, "mint" if signed and not multiple else "warn")),
            d.cols(1, 1.55, right, left), d.panel("Your messages about this visit", d.stack(*follow)) if follow else "")
        return k.desk("CL08", body, actions=actions, ctx=dict(patientId=pid, visitId=visitId, id=visitId), dialogs=dialogs)

    # CL09
    def noted(c, ctx, own=False):
        """The newest signed visit note in the chart, or this visit's."""
        pid = ctx.get("patientId") or g.me.get("last_patient"); vid = ctx.get("visitId"); l = [r for r in store.find(c, "documents", pid) if r["body"].get("visit_id") and r["body"]["kind"].startswith("Visit note,")] if pid else []
        l = [r for r in l if r["body"]["visit_id"] == vid] or l; l = [r for r in l if (r["body"].get("author") or "").startswith(g.me["name"] + ",")] or l if own else l; last = max(l, key=lambda r: (r["body"].get("signed_time") or r["body"]["dated"], r["key"]))["body"]["visit_id"] if l else None; return field.in_order([r for r in l if r["body"]["visit_id"] == last])[-1] if l else None

    def statement(visit, doc, v, head):
        """Medicare's own words for a note with no signature."""
        return d.dialog("attest", "Say this note is yours", d.form(f"/visits/{visit}/attest", d.txt("Medicare doesn't take a late signature. It does take a statement from the person who wrote the note, signed with the day they really signed it."), d.note("The statement", f"I, {g.me['name']}, hereby attest that the medical record entry for {words.nice_day(v['date'])} accurately reflects signatures/notations that I made in my capacity as {g.me['role']} when I treated {head['first']} {head['last']}. I do hereby attest that this information is true, accurate and complete to the best of my knowledge and I understand that any falsification, omission, or concealment of material fact may subject me to administrative, civil, or criminal liability."), d.say("mine", "I wrote this note and I've read it again", "checkbox", need=True), save="Sign the statement", document=doc))

    @k.screen("CL09", needs=["documents", "visits"], find=lambda c, ctx: dict(encounterId=r["body"]["visit_id"]) if (r := noted(c, ctx)) else None)
    def embedded(encounterId):
        k.fresh()
        with k.seen() as c:
            v = store.get(c, "visits", encounterId)
            if not v: return k.refuse("A visit note", code=404)
            pid = v["patient_id"]; head, names, odd = folder(k, c, pid); docs = field.in_order([r for r in store.find(c, "documents", pid) if r["body"].get("visit_id") == encounterId]); ents = store.get(c, "visit-entries", encounterId) if k.may("visit-entries") else None; k.note(c, "read", "A signed visit note", pid, visit=encounterId); mates = [m for m in field.team(c, people.record_rows(c, pid), names) if m["id"] != g.me["person_id"]]
        doc = docs[-1] if docs else None; b = doc["body"] if doc else {}; here = [r["body"] for r in odd if r["body"].get("visit") == encounterId or encounterId in (r["body"].get("visits") or ())]; open_ = [x for x in here if x["state"] == "open"]; own = b and (b.get("author") or "").startswith(g.me["name"] + ","); first = docs[0]["key"] if docs else None
        lines = [y["says"].strip("“”") for x in open_ for y in voices(x)]; hot = lambda t: any(l and (l in t or t in l) for l in lines); entered = (ents or {}).get("entries") or []; fig = lambda t: set(re.findall(r"\d+(?:/\d+)?(?:\.\d+)?", t)); loose = [e for e in entered if fig(e["text"]) - fig(b.get("text") or "")] if doc else []
        bare = bool(doc) and not (b.get("signed_time") or b.get("signed_at")); late = b.get("attested"); mine = bare and not late and g.me["person_id"] == v["staff_id"] and k.may_write("documents")
        cut = chunks(b.get("text")); name = words.VISIT.get(v["visit_type"], "Visit"); left = d.panel(f"{name} / {dated(v['date'])}", d.stack(label("Unsigned note with attestation" if late else "Unsigned note" if bare else "Signed chart note" if doc else "Visit information"), d.grid(2, d.sub("Author", b.get("author") or said(names, v["staff_id"], v["role"])), d.sub("Visit", f"{pid} · {clock(v.get('start')) or 'Time not set'}")), *[box(d.stack(d.txt(n or "Note", "strong"), d.txt(t, ""), d.txt("Different from another part of the chart") if hot(t) else ""), tone="warn" if hot(t) else "") for n, t in cut] or [box(d.txt("No note for this visit is in the chart yet."))],
            bar(d.txt((f"Nobody signed it. {late['name']} signed a statement {stamp(late['at'])} that it's theirs" if late else "Nobody signed this note" if bare else f"Signed {stamp(b.get('signed_time') or b.get('signed_at'))}") + f" · In the chart {stamp(doc['first_known'])}"), d.tag("Not signed", "red") if bare and not late else d.tag("Locked")) if doc else ""), f"{len(docs)} version{'s' * (len(docs) != 1)}" if docs else "")
        fix = k.url("CL10", noteId=doc["key"], patientId=pid) if doc else None
        author = next((m for m in mates if m["id"] == v["staff_id"] and (b.get("author") or "").startswith(m["name"] + ",")), None)
        progress = k.url("CL08", visitId=encounterId) if v["staff_id"] == g.me["person_id"] else None
        attest = statement(encounterId, doc["key"], v, head) if mine else ""
        right = d.panel("Chart review", d.stack(d.tag("Attested" if late else "Not signed" if bare else "Signed" if doc else "No note yet", "warn" if bare and not late or not doc else "cyan"), d.txt(f"Last received {stamp(doc['first_known'])}. Only the author can sign a correction." if doc else "There's nothing to compare until the note is in the chart.", ""), *[d.note(field.HEADS.get(x["flag"], "Two parts of the chart differ"), x["sentence"], "warn") for x in open_] or ([] if loose else [d.note("No open discrepancies", "No unresolved chart conflicts are linked to this visit.", "mint")]) if doc else [],
            d.note("Nobody signed this note", (f"{late['name']} signed a statement that it's theirs." if late else "A claim can't use it until the person who wrote it signs a statement that it's theirs. Nobody else can do it for them."), "mint" if late else "red") if bare else "",
            d.btn("Say this note is yours", tone="primary", open="attest") if mine else "", d.note("A number was entered that the note doesn't have", "; ".join(e["text"] for e in loose[:2]), "warn") if loose else "", d.row("Author", b.get("author") or said(names, v["staff_id"], v["role"])), d.btn("Correct this note", fix) if fix and own and k.may_write("documents") and not bare else d.btn("Ask the author" if author else "Ask the care team", open="ask") if doc and not own and k.may_write("message") else d.btn("Review visit progress", progress) if progress and not doc else "", d.txt("If the note is corrected, this page shows the correction and keeps the first one.")), f"{len(open_)} open" if open_ else "")
        past = d.dialog("past", "Versions of this note", d.stack(*[d.row(d.sub(("Correction" if r["body"].get("correction_reason") else "Signed version" if r["body"].get("signed_at") or r["body"].get("signed_time") else "Unsigned version") + f", {r['body'].get('author')}", r["body"].get("correction_reason") or r["body"].get("text", "")[:160]), stamp(r["body"].get("signed_time") or r["body"].get("signed_at"))) for r in docs] or [d.txt("No note yet.")]))
        body = j(d.wrap("visitband plain", d.flex(d.icon("file"), el("b", "The chart"), el("span", "/"), f"{head['first']} {head['last']}", el("span", "·"), name), d.tag("Made-up chart · Read only", "violet")), d.cols(1.55, 1, left, right), box(bar(d.sub("Chart link · Read only", "The chart keeps its own notes. A new signed version shows here when it arrives."), d.tag("Read " + stamp(doc["first_known"]), "mint") if doc else d.tag("Waiting", "warn"))))
        return k.desk("CL09", body, actions=[d.btn("Note history", open="past"), d.btn("Patient documents", f"/patients/{pid}?tab=records&show=documents", "primary")], ctx=dict(patientId=pid, visitId=encounterId, id=encounterId), dialogs=[past, attest, d.dialog("ask", "Ask the author" if author else "Ask the care team", ask_form(pid, [author] if author else mates, "A question about a signed note", encounterId, open_[0]["sentence"] if open_ else "")) if doc and not own and k.may_write("message") else ""])

    @app.get("/my/notes/<encounterId>")
    def my_own_note(encounterId):
        """One note, for the person whose visit it was. An aide's job doesn't open the chart, and somebody who left the team can't open it either, and both still have to settle their own note."""
        with k.seen() as c:
            n = c.execute("select * from my_note(%s)", (encounterId,)).fetchone()
            if not n or g.me["role"] not in FIELD_ROLES: return k.refuse("A visit note", code=404)
            head = c.execute("select body->>'first' first, body->>'last' last from part where source = 'patients' and patient_id = %s and body ? 'first' limit 1", (n["patient"],)).fetchone() or dict(first=n["patient"], last=""); k.note(c, "read", "Their own note", n["patient"], visit=encounterId)
        b, v = n["note"], n["visit"]; late = b.get("attested"); bare = not late and not (b.get("signed_at") or b.get("signed_time")); name = words.VISIT.get(v["visit_type"], "Visit")
        left = d.panel(f"{name} / {dated(v['date'])}", d.stack(label("Your note · Not signed" if bare else "Your note"), d.grid(2, d.sub("Author", b.get("author") or g.me["name"]), d.sub("Visit", f"{n['patient']} · {clock(v.get('start')) or 'Time not set'}")), *[box(d.stack(d.txt(h or "Note", "strong"), d.txt(t, ""))) for h, t in chunks(b.get("text"))] or [box(d.txt("The note has no words in it."))]))
        right = d.panel("What it needs", d.stack(d.note("Nobody signed this note", "A claim can't use it until the person who wrote it signs a statement that it's theirs. Nobody else can do it for you. If you didn't write it, tell your manager.", "red") if bare else d.note("It's signed for", f"You signed a statement {stamp(late['at'])} that it's yours." if late else f"Signed {stamp(b.get('signed_time') or b.get('signed_at'))}.", "mint"),
            d.btn("Say this note is yours", tone="primary", open="attest") if bare else "", d.txt("The note stays the way you wrote it.")))
        return k.desk("CL02", d.cols(1.55, 1, left, right), title="Your note", actions=[d.btn("Back to today", "/")], dialogs=[statement(encounterId, n["doc"], v, head)] if bare else [])

    @k.change("/visits/<encounterId>/attest", writes="documents")
    def attest_to_a_note(encounterId):
        """Medicare's own statement for a note with no signature (Program Integrity Manual, chapter 3, 3.3.2.4 D). Only the writer signs it, with today's date. The note stays as it was."""
        if request.form.get("mine") != "yes": return k.back("Check the box that says you wrote it.", again=True)
        with k.seen() as c:
            no = c.execute("select sign_my_note(%s, %s, %s) x", (encounterId, request.form.get("document", ""), "Medicare Program Integrity Manual, chapter 3, 3.3.2.4")).fetchone()["x"]
            if no == "not yours": return k.refuse("Somebody else's note")
            if no: return k.back("It's already signed for." if no == "signed" else "There's a newer version of this note. Read that one first.")
            k.note(c, "changed", "Signed a statement for an unsigned note", visit=encounterId)
        return k.back("Signed, with today's date. The note itself didn't change.")

    # CL10
    @k.screen("CL10", needs=["documents"], find=lambda c, ctx: dict(noteId=r["key"]) if (r := noted(c, ctx, True)) else None)
    def amendment(noteId):
        k.fresh()
        with k.seen() as c:
            b = store.get(c, "documents", noteId)
            if not b or not b.get("visit_id"): return k.refuse("A signed note", code=404)
            pid = b["patient_id"]; head, names, odd = folder(k, c, pid); root = noteId.split("-C")[0]; chain = field.in_order([r for r in store.find(c, "documents", pid) if r["key"].split("-C")[0] == root]); k.note(c, "read", "A signed note, to correct", pid, note=noteId); mates = [m for m in field.team(c, people.record_rows(c, pid), names) if m["id"] != g.me["person_id"]]; v = store.get(c, "visits", b["visit_id"]) or {}
        now, made = chain[-1], [r for r in chain if r["body"].get("replaces")]; here = [r["body"] for r in odd if r["body"].get("visit") == b["visit_id"] and r["body"]["state"] == "open"]; own = (b.get("author") or "").startswith(g.me["name"] + ",") and k.may_write("documents"); x = now["body"]
        old = box(d.sub(f"{'Now in the chart' if made else 'Original'} · Signed by {x.get('author')}", x.get("text") or ""), tone="warn"); cells = d.grid(2, d.field("Source record", f"{words.VISIT.get(v.get('visit_type'), 'Visit')}, {dated(b['dated'])}"), d.field("Author", x.get("author") or "Not recorded"))
        form = d.form(f"/notes/{noteId}/amendments", old, d.say("why", "Reason for correction", need=True, id="amend", hint="Describe the error and how you verified the correction."), d.say("text", "Complete corrected note", rows=9, need=True, value=x.get("text") or ""), cells, d.txt("Keep all unchanged sections. Signing adds this version with your name and today’s date. Earlier versions remain available."), save="Sign the correction", document=now["key"], ask="Sign this correction? It goes in beside the first note, with your name and today's date.")
        left = d.panel("Correct the visit note", form if own else d.stack(old, cells, d.note("Only the author can correct this note", f"{x.get('author')} signed it. Ask them, and it stays on your list until they answer."), d.btn("Ask the author", open="ask") if k.may_write("message") else ""), d.tag("Not signed yet" if own else "Read only", "cyan" if own else "mute"))
        right = j(d.panel("Correction history and follow-up", d.stack(d.rows([("Original note", el("span", "Kept", cls="mint")), ("Clinical question", el("span", "Open", cls="warn") if here else el("span", "None", cls="mint")), ("Signed corrections", str(len(made)))]), *[d.note("Open chart discrepancy", issue["sentence"], "warn") for issue in here], d.txt("Signing a correction does not close follow-up tasks.")), f"{len(here)} open"), box(d.sub("Next step · Author review" if own else "Next step · Ask the author", "Read it once more before you sign. It goes in beside the first one." if own else "They get your question with this visit attached.")))
        past = d.dialog("past", "Record history", d.stack(*[d.row(d.sub(("Correction" if r["body"].get("correction_reason") else "Signed version" if r["body"].get("signed_at") or r["body"].get("signed_time") else "Unsigned version") + f", {r['body'].get('author')}", (r["body"].get("correction_reason") or "") + (" · " if r["body"].get("correction_reason") else "") + (r["body"].get("text") or "")), stamp(r["body"].get("signed_time") or r["body"].get("signed_at"))) for r in chain])); author = next((m for m in mates if m["id"] == v.get("staff_id")), None)
        body = j(band(head, pid, f"{pid} · {dated(b['dated'])}", f"{b.get('author')} · {words.VISIT.get(v.get('visit_type'), 'Visit')}", d.tag(f"Signed {stamp(b.get('signed_time') or b.get('signed_at'))}", "violet"), d.tag("Corrected", "mint") if made else d.tag("Revision pending", "warn") if here else ""), d.cols(1.7, 1, left, right), box(bar(d.sub(f"Corrected {stamp(now['body'].get('signed_time'))}" if made else "No correction yet", now["body"].get("correction_reason") if made else "The first note, each correction and who signed it are all kept."), d.btn("View record history", open="past"))))
        return k.desk("CL10", body, actions=[d.btn("View chart note", k.url("CL09", encounterId=b["visit_id"]) or f"/patients/{pid}?tab=records&show=documents", "" if own else "primary")] + ([d.btn("Edit correction", "#amend", "primary")] if own else []), ctx=dict(patientId=pid, visitId=b["visit_id"], id=b["visit_id"]), dialogs=[past, d.dialog("ask", "Ask the author", ask_form(pid, [author] if author else mates, "A question about a signed note", b["visit_id"], here[0]["sentence"] if here else ""))])

    @k.change("/notes/<noteId>/amendments", writes="documents")
    def correct(noteId):
        f = request.form
        try:
            with k.seen() as c:
                b = store.get(c, "documents", noteId)
                if not b: return k.refuse("A signed note", code=404)
                got = field.amend(field.Folder(k, c, b["patient_id"], field.k_me()), dict(document=f.get("document") or noteId, text=f.get("text"), why=f.get("why")), k.now(c).isoformat()[:19], uuid.uuid4().hex)
        except field.No as n: return k.back(str(n))
        return k.back("Signed. The correction is beside the first note.", to=k.url("CL10", noteId=got["document"], patientId=b["patient_id"]))
