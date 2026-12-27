"""Following one problem from the words that started it to a proven end (specs/18 to 21, Ruth's day 12).

A nurse writes that a calf is swollen. FAITH opens one item for it, gets the call to the surgeon ready, drafts the order the surgeon says out loud, passes the
nurse's message to the therapist and keeps the item open until the result is in the chart and a nurse has read it. A person makes every decision.

The item is one promise record. What hangs from it (a call, an order, messages, a hold on visits) is tied to it by name, and engine/messages.py works out
where it stands from those records alone. Nobody types in a stage. Each one shows only when its own proof is in the record."""
import re
from datetime import date, datetime, timedelta
from . import line, messages as m, phones, store, words
from .line import Not, event, iso, now_of, upd
from .rules.library import read

ACTS = ("RN", "PT", "OT", "ST", "LPN", "PTA", "COTA", "MSW", "Patient care manager", "Branch manager", "Director of nursing", "Administrator", "Founder")          # who may open something to follow
THERAPY = {"PT": ("PT", "PTA"), "OT": ("OT", "COTA"), "ST": ("ST",)}
def recipes(): return {r["kind"]: r for r in reversed(m.table("problems.csv"))}
who = lambda me: dict(person=me["person_id"], name=me["name"], role=me["role"])
def item(c, key):
    b = store.get(c, "promise", key)
    if not b: raise Not("That item isn't here.")
    return b
def tie(c, key, kind, k, **more):
    b = item(c, key); l = [t for t in b.get("tied_to") or [] if t["key"] != k] + [dict(kind=kind, key=k, at=iso(now_of(c)), **more)]; upd(c, "promise", key, dict(tied_to=l), "Tied something to an item")

# ---- The start

def start(c, me, pid, visit, text, kind=None, entry=None):
    """One item for one problem. The same words on the same visit never open a second one."""
    r = recipes().get(kind) if kind else None; found = m.spotted(text); kind = kind or next(iter(found), None); r = r or recipes().get(kind)
    if not r: raise Not("FAITH's list doesn't have a name for that. Pick what it is.")
    key = f"ITEM-{visit or pid}-{kind.replace(' ', '-')}"; line.lock(c, key); now = now_of(c); had = store.get(c, "promise", key)
    if had and had["state"] not in ("proved", "let go"): return key, False
    if had: upd(c, "promise", key, dict(state="reopened"), "The same trouble came back"); event(c, key, "open again", dict(words=text), pid, who=me["name"], n=f"{now:%Y%m%d%H%M%S}"); return key, True
    store.put(c, "promise", key, dict(promise_id=key, what=r["find_out"], came_from=dict(visit=visit, entry=entry, words=found.get(kind, text), by=me["name"], at=iso(now)), problem=dict(patient=pid, kind=kind, name=r["name"]), owed_to=dict(patient=pid), has_it=dict(seat=me["role"], person=me["person_id"], name=me["name"], at=iso(now)),
        their_words=None, due=dict(by=iso(read(c).due(r["limit"], now)), limit=r["limit"]), what_done_looks_like=r["closes"], tied_to=[], handed_over=[], state="accepted"), pid, why=f"Opened an item: {r['name'].lower()}"); return key, True

# ---- The call. FAITH gets it ready and keeps the facts of it. Nothing is recorded and nobody writes down a conversation (HH-623)

def summary(c, key):
    """What to say, from the record: who, why now, what's different and what matters to the doctor. Each line says where it's from."""
    b = item(c, key); pid = b["problem"]["patient"]; p = store.get(c, "patients", pid) or {}; now = now_of(c); vs = sorted((dict(r["body"], id=r["key"]) for r in store.find(c, "visits", pid)), key=lambda v: (v["date"], v.get("start") or "")); v = next((x for x in vs if x["id"] == b["came_from"]["visit"]), None)
    ref = [r["body"] for r in store.find(c, "referrals", pid)]; plan = [r["body"] for r in store.find(c, "orders", pid) if r["body"].get("diagnoses")]; meds = [r["body"] for r in store.find(c, "medicines", pid) if not r["body"].get("stopped")]; docs = sorted((r["body"] for r in store.find(c, "documents", pid) if (r["body"].get("kind") or "").startswith("Visit note")), key=lambda d: (d["dated"], str(d.get("known_at"))))
    vital = lambda t: (re.search(r"(?:Vital signs: )?(Blood pressure [^\n]*?%)", t or "") or [None, None])[1]; r = recipes()[b["problem"]["kind"]]; watch = r["watch"].split("/"); said = lambda t: next((s.strip() for s in re.split(r"(?<=[.])\s+|\n", t or "") if set(m.tokens(s)) & set(watch)), None)
    entry = store.get(c, "visit-entries", b["came_from"]["visit"] or "") or {}; today = [x["text"] for x in entry.get("entries") or []] + [r_["body"]["words"] for r_ in store.find(c, "visit-entry", pid) if r_["body"].get("visit") == b["came_from"]["visit"] and r_["body"].get("words")]; now_v = next((vital(t) for t in reversed(today) if vital(t)), None); last = next((d for d in reversed(docs) if vital(d["text"]) and d.get("visit_id") != b["came_from"]["visit"]), None); before = next((d for d in reversed(docs) if said(d["text"]) and d.get("visit_id") != b["came_from"]["visit"]), None)
    group = {x["medicine"]: x["group"] for x in m.table("medicine-words.csv") if x["high_risk"] == "true"}; matter = [f"{x['medicine']}, a {g}" for x in meds for g in [next((g for n, g in group.items() if n in x["medicine"].lower()), None)] if g]; soc = next((v_["date"] for v_ in vs if v_["status"] == "done"), None); doc = plan and plan[-1].get("prescriber") or ref and ref[-1].get("ordering_doctor"); d = store.get(c, "practitioners", doc or "") or {}
    lines = [("Who", f"{p.get('first')} {p.get('last')}, {p.get('age')}" + (f". Home health since {words.short_day(soc)}" if soc else ""), "The chart"), ("Why now", b["came_from"]["words"], f"{b['came_from']['by']}, {b['came_from']['at'][11:16]}"),
             ("Numbers now", now_v or "Not taken yet", "This visit"), ("Last time", vital(last["text"]) if last else "Nothing on file", f"{words.short_day(last['dated'])}, {last['author']}" if last else "The chart"), ("Same spot before", said(before["text"]) if before else "Nobody has written about it before", f"{words.short_day(before['dated'])}, {before['author']}" if before else "The chart"),
             ("Medicines that matter here", ", ".join(matter) or "None on FAITH's list", "The medicine list"), ("Allergies", p.get("allergies") or "Not on file", "The chart"), ("Therapy", next((f"{words.short_day(x['date'])}, {x['role']}" for x in vs if x["status"] == "scheduled" and x["discipline"] in THERAPY and x["date"] >= f"{now:%Y-%m-%d}"), "No visit is on the schedule yet"), "The schedule")]
    return dict(doctor=doc, doctor_name=f"{d.get('first', '')} {d.get('last', '')}".strip() or d.get("name") or "The doctor", phone=d.get("phone"), lines=[dict(name=a, says=str(b_), source=c_) for a, b_, c_ in lines], ask="What would you like done today? Should therapy wait?")

def called(c, me, key, to, picked_up, minutes=None, who_answered=None):
    """The facts of a call: who, when, how long, and whether anyone picked up. There's no box for what was said."""
    b = item(c, key); pid = b["problem"]["patient"]; now = now_of(c); n = sum(t["kind"] == "call" for t in b.get("tied_to") or []) + 1; th = f"{key}-call-{n}"
    event(c, th, "sent", dict(says="The call was placed"), pid, who=me["name"], to=to, channel="Phone call", kind="Office information", ties=dict(visit=b["came_from"]["visit"], responsibility=key), why="Called a doctor")
    if picked_up: event(c, th, "received", dict(says="Their voice on the phone", who=who_answered or to, minutes=minutes), pid, who=me["name"], to=to, channel="Phone call", kind="Office information", ties=dict(visit=b["came_from"]["visit"], responsibility=key), why="A doctor picked up")
    else: event(c, th, "never arrived", dict(why="Nobody picked up"), pid, who=me["name"], to=to, channel="Phone call", kind="Office information", ties=dict(responsibility=key), why="Nobody picked up")
    tie(c, key, "call", th, to=to, picked_up=bool(picked_up)); return th

def ordered(c, me, key, text, doctor, read_back):
    """The doctor said it out loud. The nurse wrote it, read it back, and signs for taking it. The doctor's own signature is a different one and comes later."""
    if me["role"] not in ("RN", "PT", "OT", "ST", "Patient care manager", "Director of nursing"): raise Not("Only a nurse, a therapist or a clinical manager can take an order from a doctor.")
    text = " ".join(str(text or "").split())
    if not text: raise Not("Write the order in the doctor's words.")
    if not read_back: raise Not("Read it back to the doctor first, then check the box.")
    b = item(c, key); pid = b["problem"]["patient"]
    if not any(t["kind"] == "call" and t.get("picked_up") for t in b.get("tied_to") or []): raise Not("Nobody has written down a call that was answered, so there's nobody this order could've come from yet.")
    line.lock(c, "order", pid); now = now_of(c); k = c.execute("select order_number(%s, %s, %s) k", (pid, now.date().isoformat(), doctor)).fetchone()["k"]
    if store.get(c, "orders", k): raise Not("That order is already written.")
    store.put(c, "orders", k, dict(order_id=k, patient_id=pid, kind="Change of plan", text=text, taken=now.date().isoformat(), taken_at=iso(now), taken_by=me["person_id"], prescriber=doctor, route="Phone", spoken=True, read_back=dict(by=me["person_id"], name=me["name"], at=iso(now)), nurse_signed=dict(by=me["person_id"], name=f"{me['name']}, {me['role']}", at=iso(now)), item=key), pid, why="Took an order by phone")
    tie(c, key, "order", k); return k

# ---- Telling somebody on the care, and what they do about it

def draft(c, key, hold=True):
    """The message FAITH gets ready for the therapist. It says what was seen and what's asked, and nothing it can't point to."""
    b = item(c, key); o = next((store.get(c, "orders", t["key"]) for t in reversed(b.get("tied_to") or []) if t["kind"] == "order"), None); first = (store.get(c, "patients", b["problem"]["patient"]) or {}).get("first")
    return f"{first}: {b['came_from']['words'].rstrip('.')}. " + (f"New order: {o['text'].rstrip('.')}. " if o else "") + ("Please hold the next therapy visit until the result is in the chart. I'll tell you when it's read." if hold else "Please look at this before your next visit.")
def tell(c, me, key, to, text, hold=True):
    """Writes the message. push() sends it once this is saved."""
    text = str(text or "").strip()
    if not text: raise Not("The message is empty.")
    b = item(c, key); pid = b["problem"]["patient"]; p = c.execute("select person_id, name, role from person where person_id = %s and active and kind = 'person'", (to,)).fetchone(); now = now_of(c)
    if not p: raise Not("Pick who it goes to.")
    k = f"MSG-{key}-{to}" + (f"-{sum(t['kind'] == 'message' for t in b.get('tied_to') or []) + 1}" if any(t["kind"] == "message" and t.get("to") == to for t in b.get("tied_to") or []) else "")
    store.put(c, "message", k, dict(message_id=k, about=dict(visit=b["came_from"]["visit"], patient=pid, kind="Hold a visit" if hold else "Something changed", item=key, sent_by=me["person_id"], sent_by_name=f"{me['name']}, {me['role']}"), to=dict(person=p["person_id"], seat=p["role"], name=p["name"]), why_them="On this patient's care", why_now="A visit could go ahead before the result is back." if hold else "It changes the next visit.", words=text, where="Inbox", made_at=iso(now), was_it_needed="not known yet", after_hours=line.after_hours(now)), pid, why="Told somebody on the care")
    event(c, k, "made", dict(words=text, by=me["name"]), pid, who=me["name"], to=p["name"], channel="FAITH", ties=dict(visit=b["came_from"]["visit"], employee=to, responsibility=key)); tie(c, key, "message", k, to=to, hold=hold); return k
def push(s, k, by=None):
    """Hands it to the company that wakes a phone up. What comes back is a receipt, and whether it landed."""
    with line.as_line(s, by) as c:
        b = store.get(c, "message", k); pid = b["about"]["patient"]; r = phones.send(c, k, "push", staff=b["to"]["person"])
        if not r: return "Both phone companies are down. It's in their FAITH inbox, and nothing has gone to their phone."
        event(c, k, "sent", dict(receipt=r["receipt"], company=r["company"]), pid, who="FAITH", to=b["to"]["name"], channel="FAITH", by=r["company"])
        if r["landed"]: event(c, k, "delivered", dict(receipt=r["receipt"], says="The company says it reached the phone"), pid, who="FAITH", to=b["to"]["name"], channel="FAITH", by=r["company"]); upd(c, "message", k, dict(delivered_at=iso(now_of(c))), "It got to their phone"); return None
        event(c, k, "never arrived", dict(why=r["why"], company=r["company"]), pid, who="FAITH", to=b["to"]["name"], channel="FAITH", by=r["company"], n=f"{now_of(c):%H%M%S}"); return "It went out and didn't reach their phone. Call them."

def mine(c, me, k):
    b = store.get(c, "message", k)
    if not b or (b.get("to") or {}).get("person") != me["person_id"]: raise Not("That message wasn't sent to you.")
    return b
def opened(c, me, k):
    b = mine(c, me, k)
    if not b.get("received_at"): upd(c, "message", k, dict(received_at=iso(now_of(c))), "Opened a message")
    event(c, k, "received", dict(says="They opened it in FAITH"), b["about"].get("patient"), who=me["name"], to="FAITH", channel="FAITH")
def said_back(c, me, k, text):
    """Their own words. Copying the message back isn't understanding it, so that doesn't count."""
    b = mine(c, me, k); t = " ".join(str(text or "").split())
    if len(m.tokens(t)) < 3: raise Not("Say it in a few of your own words.")
    if m.plain(t) in m.plain(b["words"]): raise Not("Those are the message's words. Say it in your own.")
    event(c, k, "understood", dict(words=t), b["about"].get("patient"), who=me["name"], to=b["about"].get("sent_by_name"), channel="FAITH")
def tapped(c, me, k):
    b = mine(c, me, k); upd(c, "message", k, dict(acknowledged_at=iso(now_of(c))), "Tapped that they have it"); event(c, k, "acknowledged", dict(says="A tap"), b["about"].get("patient"), who=me["name"], to=b["about"].get("sent_by_name"), channel="FAITH")
def accepted(c, me, k, text, by):
    """What they'll do and by when, in their own words. A tap doesn't count for this."""
    b = mine(c, me, k); t = " ".join(str(text or "").split())
    if len(m.tokens(t)) < 2: raise Not("Say what you'll do.")
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", str(by or "")): raise Not("Say by when.")
    if by < iso(now_of(c))[:16]: raise Not("That time has passed.")
    event(c, k, "accepted", dict(words=t, by=by), b["about"].get("patient"), who=me["name"], to=b["about"].get("sent_by_name"), channel="FAITH")

def hold(c, me, k, text):
    """The hold goes on the schedule itself, where the next person to plan a visit will meet it."""
    b = mine(c, me, k); pid = b["about"]["patient"]; it = b["about"].get("item"); d = next((d for d, r in THERAPY.items() if me["role"] in r), None)
    if not d: raise Not("Only a therapist can hold a therapy visit.")
    key = f"HOLD-{it}-{d}"; line.lock(c, key); had = store.get(c, "visit-hold", key)
    if had and not had.get("lifted_at"): return key
    now = now_of(c); store.put(c, "visit-hold", key, dict(patient=pid, discipline=d, item=it, message=k, from_=iso(now), by=me["person_id"], name=f"{me['name']}, {me['role']}", words=" ".join(str(text or "").split())[:300] or "Held until the result is in the chart", until=item(c, it)["what_done_looks_like"], lifted_at=None), pid, why="Held therapy"); tie(c, it, "hold", key, discipline=d); return key

# ---- The end

def results(c, key):
    """Tests that came into the chart after the item was opened and fit its order."""
    b = item(c, key); r = recipes()[b["problem"]["kind"]]; names = r["tests"].split("/"); since = b["came_from"]["at"][:10]
    return [dict(x["body"], key=x["key"]) for x in store.find(c, "lab-and-imaging", b["problem"]["patient"]) if x["body"]["date"] >= since and x["body"].get("in_chart_at") and any(n in x["body"]["test"].lower() for n in names)] + m.answered(r, [(t["key"], store.get(c, "orders", t["key"])) for t in b.get("tied_to") or [] if t["kind"] == "order"])
def read_result(c, me, key, result, text, go_on, look_on=None):
    """A nurse read the result and says what happens to therapy. That's the closing rule. FAITH never reads one for anybody."""
    if me["role"] not in ("RN", "Patient care manager", "Director of nursing"): raise Not("A registered nurse reads the result.")
    b = item(c, key); pid = b["problem"]["patient"]; r = next((x for x in results(c, key) if x["key"] == result), None); now = now_of(c)
    if not r: raise Not("That result isn't in the chart.")
    t = " ".join(str(text or "").split())
    if not t: raise Not("Write what it says, in your words.")
    look_on = str(look_on or "")[:10]
    if look_on <= now.date().isoformat(): raise Not("Pick a later day to look again.")
    tie(c, key, "look", look_on); event(c, key, "resolved", dict(words=t, result=result, by=me["name"], go_on=bool(go_on)), pid, who=me["name"], to="The team", channel="FAITH", kind="Clinical documentation"); upd(c, "promise", key, dict(state="proved"), "The result is in and read"); told = []
    if go_on:
        for h in [t_ for t_ in b.get("tied_to") or [] if t_["kind"] == "hold"]:
            x = store.get(c, "visit-hold", h["key"])
            if x and not x.get("lifted_at"): upd(c, "visit-hold", h["key"], dict(lifted_at=iso(now), lifted_by=me["name"], lifted_why=t), "Therapy can go on"); told.append(x["by"])
    return told
def say_go(c, me, key, to, text): return tell(c, me, key, to, text, hold=False)

def hand_over(c, me, key, to, why, by=None, backup=None):
    """The item moves only when the other person takes it. Until then it's still with whoever had it (HH-572)."""
    b = item(c, key); p = c.execute("select person_id, name, role from person where person_id = %s and active and kind = 'person'", (to,)).fetchone(); now = now_of(c); why = " ".join(str(why or "").split())
    if not p: raise Not("Pick who gets it.")
    if p["person_id"] == b["has_it"].get("person"): raise Not(f"{p['name']} already has it.")
    if not why: raise Not("Say why it's moving, and what's still open.")
    if by and by <= iso(now)[:16]: raise Not("That time has passed.")
    q = c.execute("select person_id, name, role from person where person_id = %s and active and kind = 'person'", (backup,)).fetchone() if backup else None; past = [dict(x, asked=False, ended=x.get("ended") or "Asked somebody else") if x.get("asked") else x for x in b.get("handed_over") or []]
    upd(c, "promise", key, dict(handed_over=past + [dict(asked=True, was=b["has_it"], to=p["name"], to_person=p["person_id"], role=p["role"], why=why, at=iso(now), by=by or None, backup=q and dict(person=q["person_id"], name=q["name"], role=q["role"]))]), "Asked somebody to take an item"); return p
def turn_down(c, me, key, why):
    b = item(c, key); l = b.get("handed_over") or []; a = next((x for x in l if x.get("asked") and x["to_person"] == me["person_id"]), None); why = " ".join(str(why or "").split())
    if not a: raise Not("Nobody asked you to take this one.")
    if not why: raise Not("Say why, so they know who to ask next.")
    upd(c, "promise", key, dict(handed_over=[dict(x, asked=False, ended=f"Said no: {why}") if x is a else x for x in l]), "Turned an item down")
def take(c, me, key):
    line.lock(c, key); b = item(c, key); l = b.get("handed_over") or []; now = iso(now_of(c)); a = next((x for x in l if x.get("asked") and (x["to_person"] == me["person_id"] or x.get("by") and now[:16] > x["by"] and (x.get("backup") or {}).get("person") == me["person_id"])), None)
    if not a: raise Not(f"Nobody's asking you to take this one now. {b['has_it'].get('name') or 'Nobody'} has it.")
    if a["to_person"] == me["person_id"] and a.get("by") and now[:16] > a["by"]: raise Not("The time to answer has passed. Ask whoever sent it to ask again.")
    upd(c, "promise", key, dict(has_it=dict(seat=me["role"], person=me["person_id"], name=me["name"], at=iso(now_of(c))), handed_over=[{k: v for k, v in {**x, "taken_at": iso(now_of(c))}.items() if k != "asked"} if x is a else x for x in l]), "Took an item")
