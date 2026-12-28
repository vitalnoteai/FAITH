"""A visit from the clinician's device to a signed note (specs/22). The phone, the tablet and the desk all come through here.

    pack(k, c)                 what a device needs for the day ahead, so a visit works with no signal
    take(k, device, batch)     what a device sends back, one thing at a time, each with its own number. The same number twice counts once
    asks(c, v)                 what ADAPT needs to know about one visit: its type, its sections and the rules in force on its day
    versions(rows)             the versions of a note, and which ones stand

What was entered is kept word for word and never changes. A note is a version: the entries in order, and what the clinician placed,
picked, answered and opened. Two devices that both started from the same version leave two, and only the visit's own clinician picks."""
import csv, functools, hashlib, json, os, re, traceback
from datetime import datetime
from . import access, adapt, cover, db, engine, follow, line, medicines, messages, outage, people, phones, store, words
from .adapt import chart, model
from .adapt.check import check
from .engine import visits as V
from .rules import library
from .rules.library import HERE, NoRule

HEADS = {"scores_contradict": "Two scores differ", "note_copied_forward": "The same numbers again", "need_ended_visits_went_on": "The need may have ended", "wrong_person_did_assessment": "Who completed it"}          # what a card about two parts of a chart that disagree is called
NAMES = {s: s.replace("_", " ").capitalize() for s in adapt.SECTIONS}
SCORED = {"SOC", "ROC", "RECERT", "FOLLOWUP", "DC"}          # the visits that send Medicare an assessment with the ten items
POINT = {"SOC": (1, "Start of care"), "ROC": (3, "Resumption of care"), "RECERT": (4, "Recertification"), "FOLLOWUP": (5, "Other follow-up"), "DC": (9, "Discharge")}
NOT_TRIED = {"07": "They refused", "09": "Not something they did before", "10": "Couldn't be tried in this home", "88": "Not tried for a medical or safety reason"}
DISC = {"RN": "SN", "LPN": "SN", "PT": "PT", "PTA": "PT", "OT": "OT", "COTA": "OT", "ST": "ST", "MSW": "MSW", "AIDE": "AIDE"}

ODD = re.compile("[\ud800-\udfff\x00]")
def storable(x):
    """What the database can hold. Half of a picture character, or an empty byte, would stop everything sent with it."""
    return ODD.sub("\ufffd", x) if isinstance(x, str) else [storable(y) for y in x] if isinstance(x, list) else {storable(k): storable(v) for k, v in x.items()} if isinstance(x, dict) else x

class No(Exception):
    """Something a device sent that can't be kept as it is. The device keeps it and shows why."""

class Wait(No):
    """Not yet. What this stands on hasn't come. The device keeps it and sends it again by itself."""

# ---- What this visit has to show

@functools.lru_cache
def _rules():
    with open(os.path.join(HERE, "adapt-rules.csv"), encoding="utf-8", newline="") as h: return [dict(r, met="|".join(adapt.cue(m.strip()) for m in r["met"].split(";"))) for r in csv.DictReader(h)]

def may_open(v, role, lib, only_therapy=False):
    """(yes, why not). HH-648: the license decides, by the rule library, on the visit's own day."""
    try: t = lib.visit_type(v["visit_type"], v["date"])
    except NoRule: return False, "FAITH has no rule for this kind of visit on this day, so it can't say who may do it."
    if role not in t.data["who"]: return False, f"{t.name} is for {t.data['who_words'][0].lower() + t.data['who_words'][1:] if not t.data['who_words'][:2].isupper() else t.data['who_words']}. The office can give it to someone who may do it."
    if v["visit_type"] == "SOC" and role in ("PT", "OT", "ST") and not only_therapy: return False, "Nursing is ordered here, so a registered nurse does the start of care."
    return True, None

def asks(v, lib, diagnoses=(), payer=None, low=False):
    """The visit as ADAPT sees it. The rules carry their version and their dates, one tap away (HH-630)."""
    t = lib.visit_type(v["visit_type"], v["date"]); disc = v["discipline"] or DISC.get(v["role"], ""); rules = []
    for r in _rules():
        if v["visit_type"] not in r["visits"].split() or disc not in r["who"].split() or r["starts_on"] and v["date"] < r["starts_on"] or r["ends_on"] and v["date"] > r["ends_on"]: continue
        if r["when"] == "medicare" and payer and payer.data.get("kind") == "Medicaid" or r["when"] == "plan is low" and not low: continue
        x = payer if r["item"] == "payer rule" else t; rules.append(dict(section=r["section"], question=r["question"], why=r["why"], met=r["met"], order=int(r["order"]), rule=dict(id=r["rule"], name=x.name, version=x.version, starts_on=x.starts_on and str(x.starts_on), ends_on=x.ends_on and str(x.ends_on), source=x.source, where=x.where_in_source)))
    return dict(type=v["visit_type"], discipline=disc, sections=list(t.data["sections"]), diagnoses=list(diagnoses), rules=rules)

def instrument(v, lib):
    """The assessment form in force on the day it's finished."""
    try: r = lib.at("limit", "major-change", v["date"]); return "OASIS-E2" if v["date"] >= "2026-04-01" else "OASIS-E1", r
    except NoRule: return None, None

# ---- Versions

def versions(rows):
    """{all: every version oldest first, heads: the ones nothing came after, signed: the newest signed one}. rows come from my_visit or the record."""
    all_ = sorted((dict(r["body"], id=r["record_key"], at=str((r["body"].get("from_device") or {}).get("at") or r["first_known"])) for r in rows if r["source"] == "note-version"), key=lambda x: (x["at"], x["id"]))
    parents = {(x.get("changes_from") or {}).get("version") for x in all_}; heads = [x for x in all_ if x["id"] not in parents and not ((p := x.get("picked_by")) and p["kept"] != x["id"])]
    return dict(all=all_, heads=heads, signed=next((x for x in reversed(all_) if x.get("signed_by")), None))

def words_of(ver, rows):
    """A version's entries, with their words."""
    by = {r["record_key"]: r["body"] for r in rows if r["source"] == "visit-entry"}
    return [dict(n=e["n"], at=by[e["uid"]]["entered_at"], how=by[e["uid"]]["how"], text=by[e["uid"]]["words"], uid=e["uid"]) for e in ver["entries"] if e["uid"] in by]

def checksum(lines): return hashlib.sha256(json.dumps([[l["section"], l["text"]] for l in lines], ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
def written(note, ask):
    """The note as it goes in the chart, one section to a line. A section that wasn't done says so and why. Nothing else is added."""
    out = []; stop = lambda t: t if re.search(r"[.!?][\"\u201d]?$", t) else t + "."
    for s in note["sections"]:
        l = [stop(x["text"]) for x in note["lines"] if x["section"] == s["section"]]
        if s["answer"]: l.append(stop(("No skilled need today: " if s.get("no_need") else "Not done: ") + s["answer"]))
        if l: out.append((s["section"], " ".join(l)))
    return out

HEAD = re.compile(rf"^({'|'.join(sorted(map(re.escape, NAMES.values()), key=len, reverse=True))}):[ \t]*(.*)$"); BY_NAME = {n: s for s, n in NAMES.items()}
def parts_of(text, first="narrative"):
    """{section: words}, from a signed note or a correction to one. A line with no part's name in front goes with the part above it. The phone cuts it the same way (static/field/data.js)."""
    out, on = {}, first
    for l in str(text or "").split("\n"):
        if m := HEAD.match(l): on, l = BY_NAME[m[1]], m[2]
        if l.strip(): out[on] = f"{out[on]}\n{l.strip()}" if on in out else l.strip()
    return out

# ---- One visit, as the server knows it

class Visit:
    """One of this person's own visits, whole. Nobody else's comes through here."""
    def __init__(self, k, c, vid, me=None):
        me = me or k_me(); self.k, self.c, self.id, self.me = k, c, vid, me; self.v = store.get(c, "visits", vid)
        if not self.v: raise No("This visit isn't one you can see any more. The office can tell you what changed.")
        if self.v["staff_id"] != me["person_id"]: raise No("This visit belongs to someone else.")
        self.pid = self.v["patient_id"]; self.lib = library.read(c); self.load()
    def load(self): self.rows = self.c.execute("select * from my_visit(%s)", (self.id,)).fetchall(); self.vs = versions(self.rows); return self
    def ask(self):
        if not hasattr(self, "_ask"):
            r = self.c.execute("select body from worked_out where source = 'brief' and record_key = %s", (self.id,)).fetchone(); plan = (r["body"].get("plan") if r else None) or {}; dx = [x["words"] for o in store.find(self.c, "orders", self.pid) for x in o["body"].get("diagnoses") or ()]
            try: payer = self.lib.payer(plan["payer"], self.v["date"]) if plan.get("payer") else None
            except NoRule: payer = None
            self._ask = asks(self.v, self.lib, list(dict.fromkeys(dx)), payer, bool(payer and plan.get("low")))
        return self._ask
    def may(self):
        r = store.find(self.c, "referrals", self.pid); return may_open(self.v, self.me["role"], self.lib, bool(r) and not any("SN" in (x["body"].get("disciplines") or ()) for x in r))
    def plain(self, ver): return adapt.draft(words_of(ver, self.rows), ver.get("decided") or {}, self.ask())
    def note(self, ver): return model.tidy(self.plain(ver), words_of(ver, self.rows), model.kept(ver))
    def paper(self):
        """The newest signed paper on this visit, whether that's the note or a correction to it: (its number, what's in it)."""
        r = self.c.execute("select doc, note from my_note(%s)", (self.id,)).fetchone(); return (r["doc"], r["note"]) if r else (None, None)
    def corrected(self):
        """The correction that stands on this visit's note now, when there is one. A signature that hasn't seen it can't take its place."""
        if not self.vs["signed"]: return None
        doc, b = self.paper(); return dict(b, doc=doc) if b and b.get("correction_reason") else None
    def scores(self): return next((r for r in self.rows if r["source"] == "function-comparison"), None)
    def put(self, source, key, body, why=None): return store.put(self.c, source, key, body, self.pid, why=why, batch=self.batch(why))
    def batch(self, why):
        if not hasattr(self, "_batch"): self._batch = self.c.execute("insert into batch(name, added_by, typed_by, records, parts) values (%s, %s, %s, 1, 1) returning batch_id", ((why or "A visit from a device")[:200], self.me["person_id"], self.me["signed_in"])).fetchone()["batch_id"]
        return self._batch

def k_me():
    from flask import g
    return g.me

# ---- What a device sends. Each one takes (visit, what it says, when it happened on the device, its own number) and gives back what the device should know

def arrive(x, b, at, uid):
    ok, why = x.may()
    if not ok: raise No(why)
    if x.v["status"] == "done" and not x.v.get("arrived"):          # charted somewhere else first. A device that was already in the home before the office heard of it, and only had no signal, still counts
        r = x.c.execute("select min(known_at) t from part where source = 'visits' and record_key = %s and body->>'status' = 'done'", (x.id,)).fetchone()
        if not r["t"] or at >= str(r["t"])[:19].replace(" ", "T"): raise No("This visit is already in the chart.")
    if b.get("fix"): return mend(x, b, at, "arrived", "start", "arrival")
    if x.v["status"] == "missed" and b.get("after_all"): x.put("visits", x.id, dict(start=at[:16], arrived=at, status="scheduled", **made(x)), "Got in after all"); return dict(arrived=at)          # nobody answered, and then somebody did. Why it wasn't made stays in the visit's history
    if x.v.get("arrived") and fixed_before(x, "arrived"): return dict(arrived=x.v["arrived"])
    if x.v.get("arrived"):          # another device said so first. The earlier time stands, and a visit that's over stays over
        first = min(at, x.v["arrived"])
        if first < x.v["arrived"] and not x.v.get("note_signed"): x.put("visits", x.id, dict(start=first[:16], arrived=first), "Arrived earlier, by another device")
        return dict(arrived=first if not x.v.get("note_signed") else x.v["arrived"])
    x.c.execute("select make_visit(%s)", (x.id,)); x.put("visits", x.id, dict(start=at[:16], arrived=at, status="scheduled", **made(x)), "Arrived"); return dict(arrived=at)

def fixed_before(x, what): return any(y["what"] == what for y in x.v.get("times_changed") or ())
def mend(x, b, at, what, field, name):
    """A time that was typed wrong, said again by the person who was there. The first one stays on the visit with why it changed, and the new one is final over whatever another device says later."""
    was, why = x.v.get(what), " ".join(str(b.get("why") or "").split())[:300]
    if not was: raise No(f"There's no {name} for this visit yet.")
    if not why: raise No("Say why the time is changing.")
    if x.v.get("note_signed"): raise No("The note is signed, so the times on this visit are final here. If one is wrong, tell the office.")
    if what == "arrived" and x.v.get("left") and at >= x.v["left"] or what == "left" and at <= x.v["arrived"]: raise No("The time you left has to be after the time you arrived.")
    if at == was: return {what: at}
    x.put("visits", x.id, {what: at, field: at[:16], "times_changed": [*(x.v.get("times_changed") or ()), dict(what=what, was=was, now=at, why=why, by=x.me["person_id"])]}, f"Changed the time of {name}"); return {what: at}

def made(x): return {f: None for f in ("missed_reason", "told", "new_plan") if x.v.get(f)}          # somebody was there after all, so why it wasn't made isn't so

def entry(x, b, at, uid):
    t = b.get("text")
    if not isinstance(t, str) or not t.strip(): raise No("There were no words in this entry.")
    if b.get("how") not in ("tap", "type", "dictate"): raise No("An entry is tapped, typed or dictated.")
    x.put("visit-entry", uid, dict(entry_id=uid, visit=x.id, patient=x.pid, entered_by=x.me["person_id"], entered_at=at, how=b["how"], words=t, on_device_only=False, **{f: b[f] for f, t_ in (("key", str), ("instead", list)) if b.get(f) and isinstance(b[f], t_)}), "What was entered"); x.load(); return {}          # key, instead: which box it came from, and the entries it takes the place of

def seconds(b):
    """HH-649: how long a clinician spent charting since the last version, as the device counted it. A number that can't be right is left out."""
    n = b.get("seconds"); return n if type(n) is int and 0 < n <= 14400 else None

def version(x, b, at, uid, device=None):
    have = {r["record_key"] for r in x.rows if r["source"] == "visit-entry"}; ids = [e["uid"] for e in b.get("entries") or ()]; ns = [e["n"] for e in b.get("entries") or ()]
    if not set(ids) <= have: raise Wait("Some of what this note stands on hasn't arrived yet.")
    if len(set(ns)) != len(ns) or not all(isinstance(n, int) for n in ns): raise No("Two entries have the same number.")
    base = b.get("changes_from"); known = {v["id"]: v for v in x.vs["all"]}
    if base and base not in known: raise Wait("The version this one changes hasn't arrived yet.")
    new = dict(version_id=uid, visit=x.id, entries=[dict(n=e["n"], uid=e["uid"]) for e in b.get("entries") or ()], decided={k: b.get("decided", {}).get(k) for k in ("placed", "picked", "not_done", "opened", "struck", "form") if b.get("decided", {}).get(k)}, from_device=dict(device=device, person=x.me["person_id"], at=at, **({"seconds": seconds(b)} if seconds(b) else {})), chart_state="draft")
    cut = model.shorten(x.plain(new), words_of(new, x.rows), base and x.plain(known[base]), base and known[base], go) if (go := model.drafter(x.c)) or base and model.short(known[base]) else None; new["lines"] = dict(short=cut)          # HH-650
    mine = x.note(new); before = x.note(known[base]) if base else dict(lines=[]); was, now = [(l["section"], l["text"]) for l in before["lines"]], [(l["section"], l["text"]) for l in mine["lines"]]
    new["changes_from"] = dict(version=base, added=[list(l) for l in now if l not in was], gone=[list(l) for l in was if l not in now]) if base else None; new["lines"] = dict(checksum=checksum(mine["lines"]), n=len(mine["lines"]), **({"short": cut} if cut else {})); x.put("note-version", uid, new, "A version of the note"); x.load()
    two = len(x.vs["heads"]) > 1
    if two and x.v.get("held") != TWO: x.put("visits", x.id, dict(held=TWO))
    if not two: x.put("visit-entries", x.id, dict(visit_id=x.id, patient_id=x.pid, visit_type=x.v["visit_type"], role=x.v["role"], entries=[{k: e[k] for k in ("n", "at", "how", "text")} for e in words_of(new, x.rows) if e["n"] not in (new["decided"].get("struck") or ())]))
    return dict(checksum=new["lines"]["checksum"], left=mine["left"], two=[h["id"] for h in x.vs["heads"]] if two else [], **({"short": cut} if cut else {}))
TWO = "Two versions of this note. The clinician who made the visit has to pick one."

def pick(x, b, at, uid):
    heads = {h["id"] for h in x.vs["heads"]}; keep = b.get("version")
    if keep not in heads or len(heads) < 2: raise No("There aren't two versions to choose from any more.")
    for h in heads: x.put("note-version", h, dict(picked_by=dict(person=x.me["person_id"], at=at, kept=keep)), "Picked between two versions")
    x.put("visits", x.id, dict(held=None)); x.load(); ver = x.vs["heads"][0]; x.put("visit-entries", x.id, dict(visit_id=x.id, patient_id=x.pid, visit_type=x.v["visit_type"], role=x.v["role"], entries=[{k: e[k] for k in ("n", "at", "how", "text")} for e in words_of(ver, x.rows) if e["n"] not in (ver["decided"].get("struck") or ())])); return dict(kept=keep)

def scores(x, b, at, uid):
    """HH-633. The clinician's own scores, first. The answer has what others wrote, because now the scores are in."""
    if x.v["visit_type"] not in SCORED: raise No("This kind of visit has no function scores.")
    ok, why = x.may()
    if not ok: raise No(why)
    items = b.get("items") or {}; fair = {name: s for name, s in items.items() if name in V.ITEM and (s in (1, 2, 3, 4, 5, 6) or s in NOT_TRIED)}
    if set(fair) != set(V.ITEM): raise No("Each of the ten needs a score from 1 to 6, or why it wasn't tried.")
    old = x.scores()
    if old and old["body"].get("scored_at") and old["body"].get("ten_items") != fair: raise No(f"Your scores for this visit are already in{f', and they add up to ' + str(old['body']['total']) if old['body'].get('total') else ''}. These are different. Look at both, and keep one.")
    num = list(fair.values()); a = x.v.get("assessment_id") or f"{x.id}-A"
    x.put("function-comparison", f"{x.id}-FC", dict(comparison_id=f"{x.id}-FC", assessment=a, ten_items=fair, total=sum(num) if all(isinstance(s, int) for s in num) else None, scored_at=(old["body"].get("scored_at") if old else None) or at), "Function scores"); x.load(); return dict(comparison=compare(x))

def compare(x):
    """What other disciplines wrote about the ten things that week. Nothing comes back before the clinician's own scores are in, and that's decided here, not on the screen."""
    s = x.scores()
    if not s or not s["body"].get("scored_at"): raise No("Your own scores come first. Then FAITH shows what others wrote.")
    p, ag = engine.chart(x.k.s, x.pid); items = {n: v for n, v in s["body"]["ten_items"].items() if isinstance(v, int)}; got = V.against(p, ag, items, x.v["date"], x.v["discipline"] or DISC.get(x.me["role"]))
    if not s["body"].get("shown_at"): x.put("function-comparison", s["record_key"], dict(shown_at=max(str(x.k.now(x.c))[:16].replace(" ", "T"), s["body"]["scored_at"])), "Showed the comparison")
    return [dict(item=n, name=V.ITEM[n], score=items[n], means=V.SCORE[items[n]], said=[dict(who=y["who"], role=y["role"], date=y["date"], words=y["line"]) for y in l]) for n, l in got.items()]

def settle(x, b, at, uid):
    s = x.scores()
    if not s or not s["body"].get("shown_at"): raise No("The comparison hasn't been shown yet.")
    done = dict(s["body"].get("settled") or {}); ten = dict(s["body"]["ten_items"])
    for name, d in (b.get("items") or {}).items():
        if name not in ten or d.get("did") not in ("kept", "changed", "both right"): raise No("Keep the score, change it, or say why both are right.")
        if d["did"] == "both right" and not (d.get("why") or "").strip(): raise No("Say in your own words why both are right.")
        if d["did"] == "changed":
            if d.get("score") not in (1, 2, 3, 4, 5, 6) and str(d.get("score")) not in NOT_TRIED: raise No("A changed score is a number from 1 to 6, or why it wasn't tried.")
            done[name] = dict(did="changed", was=ten[name], at=at, why=d.get("why")); ten[name] = d["score"]
        else: done[name] = dict(did=d["did"], at=at, why=d.get("why"))
    num = list(ten.values()); key = s["body"].get("assessment"); a = store.get(x.c, "assessments", key) if key else None
    if a and a.get("function_scores") and a["function_scores"] != ten:          # the assessment was finished with the scores the way they were. It has to say what she says now
        if a.get("sent_to_medicare"): raise No(f"This assessment went to Medicare on {words.short_day(str(a['sent_to_medicare'])[:10])} with the scores it had. The office sends a correction, so tell them what changed.")
        x.put("assessments", key, dict(function_scores=ten, function_total=sum(num) if all(isinstance(n, int) for n in num) else None), "A score changed")
    x.put("function-comparison", s["record_key"], dict(settled=done, ten_items=ten, total=sum(num) if all(isinstance(n, int) for n in num) else None), "Settled the comparison"); x.load(); return dict(settled=done, ten_items=ten)

def report(x, b, at, uid):
    """HH-647, HH-676, HH-688. What anybody on the care noticed, or heard from the family. It goes on the patient's one list of concerns, and to the nurse the same day."""
    t = " ".join((b.get("text") or "").split()); by = b.get("said_by") if b.get("said_by") in ("The patient", "Family or a caregiver") else None
    if not t: raise No("Say what changed.")
    x.put("concern-report", f"{uid}-c", {"patient": x.pid, "visit": x.id, "words": t, "said_by": by, "taken_by": x.me["person_id"], "role": x.me["role"], "at": at, "how": "At a visit"}, "Something changed"); nurse, why = nurse_for(x)
    if nurse == x.me["person_id"]: return dict(to="Your own list. You're the nurse on this case.")
    x.put("message", uid, dict(message_id=uid, about=dict(visit=x.id, patient=x.pid, kind="A change an aide saw" if x.me["role"] == "AIDE" else "Something changed", sent_by=x.me["person_id"], sent_by_name=f"{x.me['name']}, {x.me['role']}"), to=dict(person=nurse, seat="Nurse" if nurse else "Patient care manager"), why_them=why, why_now="It was seen at today's visit, and the next nurse to go needs it.", words=t, where="Inbox", made_at=at, was_it_needed="not known yet", after_hours=False), "A change to report"); return dict(to=nurse and x.k.names(x.c).get(nurse) or "The patient care manager")

def looked(x, b, at, uid):
    """HH-688. What somebody raised, answered at the bedside by whoever looked."""
    key, t = str(b.get("concern") or ""), " ".join((b.get("text") or "").split()); r = store.worked(x.c, "concern", x.pid, key)
    if not r: raise No("That concern isn't on this patient's list.")
    if not t: raise No("Write down what you found.")
    w, own = r[0]["body"], store.get(x.c, "concern-work", key) or {}          # what somebody answered a minute ago is in the record before it's on anybody's list
    if own.get("closed_at"): w = dict(w, state="closed", closed=dict(at=own["closed_at"], by=own.get("closed_by"), words=own.get("did")))
    was, me, same = w.get("closed") or {}, x.me["person_id"], lambda s: " ".join((s or "").split()).lower().rstrip(".") == t.lower().rstrip("."); notes = list(own.get("notes") or w.get("notes") or [])
    if "closed_at" in own and not own["closed_at"] and any(str(n["at"])[:19] > at[:19] and n.get("by") != me for n in notes):          # two answers didn't agree, and it was opened again since. What was seen before that doesn't close it. A note that isn't an answer changes nothing
        if any(same(n["words"]) for n in notes): return {}
        x.put("concern-work", key, dict(notes=sorted([*notes, dict(at=at, by=me, words=t)], key=lambda n: str(n["at"])[:19])), "An earlier answer"); return dict(both=True)
    if w["state"] != "closed" or not was.get("by") and was.get("words") == "Care ended": x.put("concern-work", key, dict(closed_at=at, closed_by=me, did=t), "A concern was answered")
    elif same(was.get("words")) or any(same(n["words"]) for n in notes): return {}
    elif was.get("by") == me: x.put("concern-work", key, dict(closed_at=at, closed_by=me, did=f"{was['words'].rstrip()} Later: {t}"), "Answered again by the same person")
    else: x.put("concern-work", key, dict(notes=[*notes, *([dict(at=str(was["at"])[:19], by=was.get("by"), words=was["words"])] if was.get("words") else []), dict(at=at, by=me, words=t)], closed_at=None, closed_by=None, did=None), "Two people answered it"); return dict(both=True)          # two people looked, and they don't say the same. It's open again until somebody reads both
    return {}

def medicine(x, b, at, uid):
    """HH-677. Whether a medicine is really in the home, or one that's there and on no list."""
    if x.me["role"] == "AIDE": raise No("A nurse or a therapist checks the medicines.")
    words = " ".join((b.get("text") or "").split())
    if b.get("key"):
        if not medicines.in_home(x.c, x.me, x.pid, str(b["key"]), bool(b.get("there")), at, visit=x.id): raise No("That medicine isn't on this patient's list.")
    elif words: medicines.found(x.c, x.me, x.pid, words, at, x.id)
    else: raise No("Say which medicine.")
    return {}

def nurse_for(x):
    """The registered nurse who saw this patient last, or is next."""
    r = [r["body"] for r in store.find(x.c, "visits", x.pid) if r["body"].get("role") == "RN" and r["body"].get("status") in ("done", "scheduled")]
    if not r: return None, "No nurse is on this case, so it goes to the patient care manager."
    return max(r, key=lambda v: (v["date"], v.get("start") or ""))["staff_id"], "The registered nurse on this case"

def leave(x, b, at, uid):
    if not x.v.get("arrived"): raise No("There's no arrival for this visit yet.")
    if b.get("fix"): return mend(x, b, at, "left", "end", "departure")
    if at < x.v["arrived"]: raise No("The time you left is before the time you arrived.")
    if x.v["status"] == "missed" and not any(r["source"] == "visit-entry" for r in x.rows): raise No("This visit is marked not made, and nothing is written on it. If you were there, write down what you did first.")
    if x.v.get("left") and (at >= x.v["left"] or x.v.get("note_signed") or fixed_before(x, "left")): return dict(left=x.v["left"])          # another device said so first. The earlier time stands, the way it does when she got there
    x.put("visits", x.id, dict(end=at[:16], left=at, status="done", **made(x), synced_at=str(x.k.now(x.c))[:16].replace(" ", "T"), miles=b.get("miles", x.v.get("miles"))), "Left"); return dict(left=at)

def missed(x, b, at, uid):
    if not (b.get("why") or "").strip() or not (b.get("told") or "").strip(): raise No("Say why, and who was told.")
    if x.v.get("arrived") and not b.get("at_the_door"): raise No("You already arrived. Finish the visit, or say what happened at the door.")
    if x.v["status"] == "done" or x.v.get("left") or x.v.get("note_signed"): raise No("This visit is in the chart as made, with the time you left or a signed note. If that's wrong, tell the office.")
    x.c.execute("select make_visit(%s)", (x.id,)); x.put("visits", x.id, dict(status="missed", missed_reason=b["why"].strip(), told=b["told"].strip(), new_plan=(b.get("plan") or "").strip() or None), "Visit not made"); return {}

def sign(x, b, at, uid):
    """HH-635, 636. One person signs one version. Everything the device checked gets checked again here."""
    ver = next((h for h in x.vs["heads"] if h["id"] == b.get("version")), None); ok, why = x.may()
    if not ok: raise No(why)
    if b.get("version") and all(v["id"] != b["version"] for v in x.vs["all"]): raise Wait("The version this signs hasn't arrived yet.")
    if len(x.vs["heads"]) > 1: raise No("There are two versions of this note. Pick one first.")
    if not ver: raise No("This isn't the newest version of the note. Open it again and read what changed.")
    if ver.get("signed_by"): return dict(signed=ver["signed_at"], chart_state=ver["chart_state"])
    if not x.v.get("arrived"): raise No("There's no arrival for this visit yet.")
    note, cut = x.note(ver), model.short(ver)
    if cut and checksum(note["lines"]) != b.get("checksum"): note, cut = x.plain(ver), None          # this device showed them their own words, so that's what they sign
    if note["left"]: raise No("Not ready to sign. " + left(note["left"]))
    if checksum(note["lines"]) != b.get("checksum"): raise No("The note isn't the one you read. Open it again before you sign.")
    fixed = x.corrected()
    if fixed and b.get("over") != fixed["doc"]: raise No(f"You corrected this note on {words.short_day(str(fixed.get('signed_time') or fixed['signed_at'])[:10])}, and this device hadn't shown you that. Read it, then sign again.")          # her correction isn't thrown away by a signature that never saw it
    s = x.scores()
    if x.v["visit_type"] in SCORED and not s: raise No("This assessment needs the ten function scores first.")
    if s and not s["body"].get("shown_at"): compare(x); s = x.load().scores()
    said = {e["n"]: e["text"] for e in words_of(ver, x.rows)}; gone = [d["said"] for d in note["dropped"] if d.get("said")]; blocked = [l["text"] for l in note["lines"] if not check(l["text"], [said[n] for n in l["n"]], gone)["ok"]]          # a line that's the clinician's own words, moved by nobody, is theirs. It's marked, never hidden
    me, now = x.me, str(x.k.now(x.c))[:16].replace(" ", "T"); text = "\n".join(f"{NAMES[s_]}: {t}" for s_, t in written(note, x.ask())); old = x.vs["signed"]; doc = f"{x.id}-N{sum(1 for v in x.vs['all'] if v.get('signed_by')) + 1}"
    for i, l in enumerate(note["lines"]): x.put("note-line", f"{uid}-L{i + 1}", dict(line_id=f"{uid}-L{i + 1}", section=f"{x.id}-{l['section']}", sentence=l["text"], came_from=[next(e["uid"] for e in ver["entries"] if e["n"] == n) for n in l["n"]], origin=l["origin"], first_dated=l.get("first_dated"), written_by="model" if l.get("drafted") else "Clinician", checked_by=f"faith.adapt.check with word list {adapt.lists()['version']}",
                                                            check_result="moved by the clinician" if l.get("moved") else "blocked, so it stays their own words" if l["text"] in blocked else "supported"))
    for q in note["sections"]:
        asked = next((y for y in note["questions"] if y["section"] == q["section"]), None); x.put("note-section", f"{x.id}-{q['section']}", dict(section_id=f"{x.id}-{q['section']}", visit=x.id, area=q["section"], needed_because=f"{words.VISIT.get(x.v['visit_type'])}, {words.DISCIPLINE.get(x.ask()['discipline'])}, version {x.lib.visit_type(x.v['visit_type'], x.v['date']).version}", state=f"no skilled need: {q['answer']}" if q["no_need"] else f"not done: {q['answer']}" if q["answer"] else "opened", question=asked and asked["question"], answer=q["answer"] or None, opened_at=(ver["decided"].get("opened") or {}).get(q["section"])))
    kind = "Visit note, " + words.DISCIPLINE.get(x.ask()["discipline"], "").lower(); x.put("documents", doc, dict(doc_id=doc, patient_id=x.pid, visit_id=x.id, kind=kind, dated=x.v["date"], author=f"{me['name']}, {me['role']}", signed_at=at[:10], signed_time=at, text=text, version=ver["id"], **({"replaces": x.paper()[0] or x.v["note_id"]} if old and x.v.get("note_id") else {})), "Signed note")
    x.put("note-version", ver["id"], dict(signed_by=dict(person=me["person_id"], name=me["name"], license=me["role"], how="Signed in on this device and pressed Sign"), signed_at=at, lines=dict(checksum=b["checksum"], n=len(note["lines"]), ids=[f"{uid}-L{i + 1}" for i in range(len(note["lines"]))], **({"short": cut} if cut else {})), route=chart.route(x.k.s), chart_state="waiting", **({"from_device": {**(ver.get("from_device") or {}), "seconds": seconds(b) + ((ver.get("from_device") or {}).get("seconds") or 0)}} if seconds(b) else {})), "Signed")
    empty = any(s_["no_need"] for s_ in note["sections"]); up = dict(note_id=doc, note_signed=at)
    if empty: up["held"] = "The note names no skilled need today."; x.put("message", f"{uid}-need", dict(message_id=f"{uid}-need", about=dict(visit=x.id, patient=x.pid, kind="No skilled need"), to=dict(person=None, seat="Patient care manager"), why_them="Decides whether this care goes on", why_now="The visit is held off the claim until someone decides.", words=f"{me['name']} found no skilled need on {words.short_day(x.v['date'])}: {next(s_['answer'] for s_ in note['sections'] if s_['section'] == 'interventions')}", where="Inbox", made_at=now, was_it_needed="not known yet", after_hours=False))
    if x.v["visit_type"] in SCORED:
        n, name = POINT[x.v["visit_type"]]; form, _ = instrument(x.v, x.lib); a = s["body"]["assessment"]; up["assessment_id"] = a
        x.put("assessments", a, dict(assessment_id=a, patient_id=x.pid, episode=x.v.get("episode"), reason=n, reason_name=name, serves_as_recertification=False, started=x.v["date"], completed=at[:10], staff_id=me["person_id"], role=me["role"], instrument=form, function_scores=s["body"]["ten_items"], function_total=s["body"]["total"], sent_to_medicare=None, medicare_reply=None), "Assessment finished")
    x.put("visits", x.id, up); x.load(); return dict(signed=at, document=doc, **chart.send(x, ver["id"]))

# ---- What isn't part of one visit

class Folder:
    """A patient's chart, for a question to someone or a late entry. Only a patient this person may see."""
    def __init__(self, k, c, pid, me):
        self.k, self.c, self.id, self.pid, self.me, self.v = k, c, pid, pid, me, {}
        if not store.find(c, "patients", pid): raise No("This patient isn't one of yours any more. The office can tell you what changed.")
    batch, put = Visit.batch, Visit.put

def team(c, rows, names):
    """Who's on this patient's care, newest first, and the care manager who answers for it."""
    seen = {}
    for r in sorted((r["body"] for r in rows if r["source"] == "visits" and r["body"].get("staff_id")), key=lambda b: b["date"], reverse=True): seen.setdefault(r["staff_id"], dict(id=r["staff_id"], name=names.get(r["staff_id"], "Someone"), role=r["role"], last=r["date"]))
    return list(seen.values()) + [dict(id=None, name="Patient care manager", role="Patient care manager", last=None)]

def ask_someone(x, b, at, uid):
    """A question or a handoff, to one person who's on this care. It's theirs only once they say so. Until then it stays with whoever asked."""
    t, to, mates = (b.get("words") or "").strip(), b.get("to"), team(x.c, people.record_rows(x.c, x.pid), x.k.names(x.c))
    if not t: raise No("There's no question in this yet.")
    who = next((m for m in mates if m["id"] == to), None)
    if not who: raise No("That person isn't on this patient's care.")
    x.put("message", uid, dict(message_id=uid, about=dict(visit=b.get("visit"), patient=x.pid, kind=(b.get("kind") or "A question")[:80], due=b.get("due"), **({"due_at": b["due_at"]} if re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", str(b.get("due_at") or "")) else {}), sent_by=x.me["person_id"], sent_by_name=f"{x.me['name']}, {x.me['role']}", **({"again": b["again"]} if ((store.get(x.c, "message", str(b.get("again") or "")) or {}).get("about") or {}).get("sent_by") == x.me["person_id"] else {})), to=dict(person=who["id"], seat=who["role"], name=who["name"]), why_them=f"On this patient's care, last visit {words.short_day(who['last'])}" if who["last"] else "Answers for this patient's care", why_now=f"An answer is needed by {b['due']}." if b.get("due") else "It was asked at the visit.", words=t, where="Inbox", made_at=at, was_it_needed="not known yet", after_hours=False), "A question to someone on the care"); return dict(to=who["name"])

def got_it(x, b, at, uid):
    """Seen, taken or turned down by the one it was sent to."""
    m = store.get(x.c, "message", str(b.get("message") or "")); did = b.get("did")
    if not m or (m.get("to") or {}).get("person") != x.me["person_id"]: raise No("This message wasn't sent to you.")
    if did not in ("here", "seen", "taken", "back", "will", "hold", "can't"): raise No("Say you have it, or that you can't take it.")
    me, key, t = x.me, b["message"], (b.get("words") or "").strip()          # reaching the phone, opening it, a tap, saying it back and saying what you'll do are five different things, and none of them stands in for another (HH-596)
    try:
        if did == "here":
            if not m.get("delivered_at"): x.put("message", key, dict(to=m["to"], about=m.get("about"), delivered_at=at), "It got to their phone"); line.event(x.c, key, "delivered", dict(says="Their phone picked it up"), x.pid, who="FAITH", to=me["name"], channel="FAITH")
            return dict(did=did)
        if did == "back": follow.said_back(x.c, me, key, t); return dict(did=did)
        if did == "will": follow.accepted(x.c, me, key, t, b.get("by")); return dict(did=did)
        if did == "hold": follow.hold(x.c, me, key, t); return dict(did=did)
        if did == "seen": x.put("message", key, dict(to=m["to"], about=m.get("about"), received_at=m.get("received_at") or at), "Opened a message"); line.event(x.c, key, "received", dict(says="They opened it in FAITH"), x.pid, who=me["name"], to="FAITH", channel="FAITH")
        if did == "taken": x.put("message", key, dict(to=m["to"], about=m.get("about"), acknowledged_at=at), "Tapped that they have it"); line.event(x.c, key, "acknowledged", dict(says="A tap"), x.pid, who=me["name"], to=(m.get("about") or {}).get("sent_by_name"), channel="FAITH")
    except line.Not as n: raise No(str(n))
    need = (m.get("about") or {}).get("line")
    if did == "taken" and need and need.startswith(f"{x.pid}:need:"): x.put("need-line", need, dict(line_id=need, patient=x.pid, from_whom=dict(person=x.me["person_id"], name=x.me["name"], role=x.me["role"])), "Took a line on the needs list")          # it moves now, and not when it was sent
    back = (m.get("about") or {}).get("sent_by")          # one FAITH sent has nobody to go back to, and an answer nobody gets is an answer lost. The care manager gets it
    if did == "can't" or t: x.put("message", uid, dict(message_id=uid, about=dict(visit=(m.get("about") or {}).get("visit"), patient=x.pid, kind="Can't take it" if did == "can't" else "An answer", answers=b["message"], sent_by=x.me["person_id"], sent_by_name=f"{x.me['name']}, {x.me['role']}"), to=dict(person=back, seat="Whoever asked", name=x.k.names(x.c).get(back)) if back else dict(person=None, seat="Patient care manager"), why_them="They asked" if back else "Answers for this patient's care", why_now="They're waiting on it." if back else "FAITH sent the first message, so nobody else would see the answer.", words=t or "I can't take this one.", where="Inbox", made_at=at, was_it_needed="not known yet", after_hours=False), "An answer")
    return dict(did=did)

def start(x, b, at, uid):
    """The clinician says these words mean trouble. One item opens and stays with them until the record shows it's over. The same trouble at the same visit never opens a second one."""
    if x.me["role"] not in follow.ACTS: raise No("Your job doesn't include this. Tell the nurse on the case.")
    try: key, new = follow.start(x.c, x.me, x.pid, x.id, (b.get("words") or "").strip(), b.get("kind") or None)
    except line.Not as n: raise No(str(n))
    return dict(item=key, new=new)
def troubles(x):
    """Words in this visit's own entries that name a kind of trouble, and whether anybody's following it yet. Whether it's trouble is for whoever wrote it to say."""
    if x.me["role"] not in follow.ACTS: return []
    said, out = {}, []; had = {r["key"]: r["body"] for r in store.find(x.c, "promise", x.pid)}
    for y in x.rows:
        if y["source"] == "visit-entry":
            for kind, w in messages.spotted(y["body"]["words"]).items(): said.setdefault(kind, w)
    for kind, w in said.items():
        r = follow.recipes()[kind]; key = f"ITEM-{x.id}-{kind.replace(' ', '-')}"; b = had.get(key); out.append(dict(kind=kind, name=r["name"], words=w, doctor=r["ask"] == "Doctor", item=b and key, over=bool(b) and b["state"] in ("proved", "let go"), has=b and b["has_it"].get("name"), due=b and (b.get("due") or {}).get("by")))
    return out

def own_papers(c, me, pid):
    """The newest signed note from each of this person's own visits. An aide's job doesn't open the chart, and a note they signed is still theirs to read and to correct."""
    V = c.execute("select record_key k from record where source = 'visits' and patient_id = %s and body->>'staff_id' = %s order by body->>'date' desc limit 30", (pid, me["person_id"])).fetchall()
    return [(r["doc"], r["note"]) for v in V if (r := c.execute("select doc, note from my_note(%s)", (v["k"],)).fetchone()) and (r["note"].get("signed_at") or r["note"].get("signed_time"))]
def own_paper(c, me, pid, doc):
    L = own_papers(c, me, pid)
    if any(b.get("replaces") == doc for _, b in L): raise No("That note was corrected already. Open the newest one and correct that, so nothing in it is lost.")
    return next((b for k, b in L if k == doc), None)

def corrects(b, uid): return f"{str(b.get('document')).split('-C')[0]}-C{uid[-7:]}"          # the number a correction gets. The phone makes the same one (static/field/data.js)
def amend(x, b, at, uid):
    """A correction to a note this person signed before. The first one stays, and both say so."""
    d, t, why = store.get(x.c, "documents", str(b.get("document") or "")) or own_paper(x.c, x.me, x.pid, str(b.get("document") or "")), (b.get("text") or "").strip(), (b.get("why") or "").strip()
    if not d or d.get("patient_id") != x.pid: raise No("That note isn't in this chart.")
    if not str(d.get("author", "")).startswith(x.me["name"] + ","): raise No("Only the person who signed a note can correct it. Ask them.")
    if not t or not why: raise No("Say what it should read, and why it's changing.")
    if t == (d.get("text") or "").strip(): raise No("Nothing has changed yet.")
    if x.c.execute("select 1 from record where source = 'documents' and patient_id = %s and body->>'replaces' = %s", (x.pid, b["document"])).fetchone(): raise No("That note was corrected already. Open the newest one and correct that, so nothing in it is lost.")
    new = corrects(b, uid); x.put("documents", new, dict(doc_id=new, patient_id=x.pid, visit_id=d.get("visit_id"), kind=d["kind"], dated=d["dated"], author=f"{x.me['name']}, {x.me['role']}", signed_at=at[:10], signed_time=at, text=t, replaces=b["document"], correction_reason=why), "A correction to a signed note")
    try: y = Visit(x.k, x.c, d["visit_id"], x.me) if d.get("visit_id") else None
    except No: y = None          # it was signed before the visit was given to somebody else
    got = chart.correct(y, y.vs["signed"], d.get("text"), t) if y and y.vs["signed"] else {}; return dict(got, document=new, **({"corrected": mended(y)} if y else {}))

def left(l):
    """What's still in the way, in one breath."""
    say = dict(unsorted=lambda x: f"{x['n']} {'fact has' if x['n'] == 1 else 'facts have'} no section yet", two=lambda x: "two numbers were given for one thing", empty=lambda x: f"{NAMES[x['section']]} {'are' if NAMES[x['section']].endswith('s') else 'is'} empty", need=lambda x: "no skilled need shows")
    out = [say[x["kind"]](x) for x in l if x["kind"] in say]; shut = [NAMES[x["section"]] for x in l if x["kind"] == "open"]
    return "; ".join(out + ([f"{', '.join(shut)} {'hasn' if len(shut) == 1 else 'haven'}'t been opened"] if shut else [])).capitalize() + "."

def offer(k, c, me, b, at):
    """A yes or a no to a visit scheduling offered. The database checks a yes, so one visit never goes to two people."""
    o = store.get(c, "visit-offer", str(b.get("offer") or "")); why = "not yours" if not o or o.get("to") != me["person_id"] else cover.settle(c, b["offer"], o, "yes" if b.get("said") == "yes" else "no", me["person_id"], (b.get("words") or "").strip()[:300] or None)
    if why: raise No(cover.NO.get(why, "That offer is over."))
    return dict(said=b.get("said"), patient=o["patient"], day=o["day"])

DO = dict(start=start, arrive=arrive, entry=entry, version=version, pick=pick, scores=scores, settle=settle, report=report, looked=looked, medicine=medicine, leave=leave, missed=missed, sign=sign, placed=lambda x, b, at, uid: chart.placed(x, b, at), again=lambda x, b, at, uid: chart.send(x, b.get("version")))
ABOUT = dict(ask=ask_someone, got=got_it, amend=amend)          # these belong to a chart, and carry the patient where the others carry the visit

ALONE = {"start", "arrive", "entry", "version"}          # what others wait for. Each of these says for itself what it's missing, so none is ever held behind the very thing that needs it
def take(k, device, batch):
    """Everything a device sent, in order. Each one lands by itself, so a problem with one never loses another."""
    me, out, held, stands = k_me(), [], set(), {}          # stands: {what a signature or a correction that's still waiting is about: true}
    def later(uid, kind, vid, b, why=None):
        held.add(vid); out.append(dict(uid=uid, state="later", **({"why": why} if why else {})))
        if kind == "sign": stands[str(b.get("version"))] = True
        if kind == "amend": stands[corrects(b, uid)] = True
    with db.as_person(k.s, me["person_id"], me["signed_in"]) as c:
        for e in batch:
            e = storable(e) if isinstance(e, dict) else {}; uid, kind, vid = str(e.get("uid") or ""), e.get("kind"), str(e.get("visit") or "")
            if not re.fullmatch(r"[A-Za-z0-9-]{8,80}", uid) or kind not in {**DO, **ABOUT, "offer": 1} or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d)?", str(e.get("at") or "")): out.append(dict(uid=uid, state="refused", why="FAITH couldn't read this.")); continue
            b = e.get("body") or {}; b = b if isinstance(b, dict) else {}
            if vid in held and kind not in ALONE or kind == "version" and str(b.get("changes_from")) in stands or kind == "sign" and str(b.get("over")) in stands: later(uid, kind, vid, b); continue          # something before it on this visit hasn't gone in, and the order counts. A note signed at two is signed before what was written at three
            c.execute("savepoint one"); c.execute("select pg_advisory_xact_lock(hashtext(%s))", (vid,))
            try:
                if not c.execute("insert into device_sent(uid, person_id, device, kind, visit) values (%s, %s, %s, %s, %s) on conflict do nothing returning uid", (uid, me["person_id"], str(device)[:80], kind, vid)).fetchone():
                    r = c.execute("select answer, person_id from device_sent where uid = %s", (uid,)).fetchone(); out.append(dict(uid=uid, state="already here", **(r["answer"] or {})) if r["person_id"] == me["person_id"] else dict(uid=uid, state="refused", why="That number was already used.")); c.execute("release savepoint one"); continue
                got = offer(k, c, me, b, e["at"]) if kind == "offer" else ABOUT[kind](Folder(k, c, vid, me), b, e["at"], uid) if kind in ABOUT else version(Visit(k, c, vid, me), b, e["at"], uid, device) if kind == "version" else DO[kind](Visit(k, c, vid, me), b, e["at"], uid)
                c.execute("update device_sent set answer = %s where uid = %s", (db.psycopg.types.json.Jsonb(got), uid)); k.note(c, "changed", f"Visit: {kind}", vid if kind in ABOUT else got["patient"] if kind == "offer" else (store.get(c, "visits", vid) or {}).get("patient_id"), visit=vid); got = dict(uid=uid, state="kept", **got); c.execute("release savepoint one"); out.append(got)
            except Wait as n: c.execute("rollback to savepoint one"); later(uid, kind, vid, b, str(n))
            except No as n: c.execute("rollback to savepoint one"); k.note(c, "refused", f"Visit: {kind}", None, visit=vid, why=str(n)[:200]); out.append(dict(uid=uid, state="refused", why=str(n)))
            except db.psycopg.errors.InsufficientPrivilege: c.execute("rollback to savepoint one"); k.note(c, "refused", f"Visit: {kind}", None, visit=vid); out.append(dict(uid=uid, state="refused", why="Your job doesn't include this."))
            except db.psycopg.OperationalError: c.execute("rollback to savepoint one"); later(uid, kind, vid, b)          # the database was busy. If it's gone, this line stops too, and the device keeps all of it
            except Exception:          # a fault in FAITH, or something no device should send. It's this one that can't go in, never the rest
                c.execute("rollback to savepoint one"); traceback.print_exc(); k.note(c, "refused", f"Visit: {kind}", None, visit=vid, why="A fault in FAITH"); out.append(dict(uid=uid, state="refused", why="FAITH had a problem with this one and couldn't keep it. Tell the office."))
    return out

# ---- What a device needs before it leaves the office

def ended(c, me, today):
    """A: this person's own license, when the one on file has run out. Nobody can offer them a visit until somebody whose job it is writes the new one down."""
    r = c.execute("select credential what, expires ends from lapsed(%s) where staff_id = %s", (today, me["person_id"])).fetchone(); return dict(r, what=words.low(r["what"])) if r else None

def pack(k, c, only=None):
    """The day, or one visit for the desk. At a desk the clock carries on from the last thing written on that visit, because the made-up agency's own clock stands still."""
    me, now = k_me(), k.now(c); today = now.date().isoformat(); lib = library.read(c); names = k.names(c); mine = people.on_day(c, today, me["person_id"]) if not only else [dict(record_key=only)]; had = {r["record_key"] for r in mine}
    late = [r["visit"] for r in c.execute("select visit from my_notes()") if r["visit"] not in had] if not only else []; out = []
    for vid in [r["record_key"] for r in mine] + late:
        try: x = Visit(k, c, vid, me)
        except No: continue
        if vid in late and not x.rows and (x.v["status"] != "scheduled" and not x.v.get("arrived") or x.v.get("note_id")): continue          # charted somewhere else, or never made. One somebody checked in to and left still needs its note
        if vid in late and x.vs["signed"] and x.vs["signed"]["chart_state"] == "arrived" and len(x.vs["heads"]) == 1 and x.vs["heads"][0].get("signed_by"): continue
        out.append(one(x, names))
    if only: now = max([now] + [now.replace(tzinfo=None).fromisoformat(t[:19]) for x in out for t in [x["arrived"], x["left_at"], *[e["at"] for e in x["entries"]], *[(y.get("from_device") or {}).get("at") for y in x["versions"]], *[y.get("signed_at") for y in x["versions"]]] if t])
    pid = (out[0]["patient"] if out else "-") if only else None; folk = {r["record_key"]: r["body"] for r in c.execute("select record_key, body from record where source = 'patients' and (%s::text is null or patient_id = %s)", (pid, pid))}; state = {r["record_key"]: r["s"] for r in c.execute("select record_key, body->>'status' s from worked_out where source = 'patient-day'")}; here = {v["patient"] for v in out}
    patients = [dict(id=i, name=f"{b['first']} {b['last']}", born=b.get("birth_date"), address=b.get("address"), phone=b.get("phone"), status=state.get(i), language=b.get("language")) for i, b in sorted(folk.items(), key=lambda x: (x[1]["last"], x[1]["first"]))]
    mail = store.find(c, "message"); cant = {a["answers"] for r in mail if isinstance(a := r["body"].get("about"), dict) and a.get("answers") and a.get("kind") == "Can't take it"}
    safe = outage.safety(c, here, k.may); off = outage.down(c)          # what a clinician needs at the door, and how old each part of it is (HH-691)
    return dict(now=now.isoformat()[:19], chart=dict(down=off and off.isoformat()[:16], heard=(off or now).isoformat()[:16]), safety=safe, agency=k.s["name"], me=dict(id=me["person_id"], name=me["name"], role=me["role"], branch=me["branch"], discipline=DISC.get(me["role"])), words=adapt.lists()["version"], drafting=dict(on=draft_on(k.s, c), says=model.SAYS[draft_on(k.s, c)]), route=chart.route(k.s), sections=NAMES,
        visits=out, license=ended(c, me, today), patients=patients, charts={i: facts(k, c, i, names) for i in sorted(here)}, inbox=inbox(k, c, out, names), sent=[dict(id=r["key"], patient=r["patient"], visit=b["about"].get("visit"), kind=b["about"].get("kind"), to=b["to"].get("name"), to_id=b["to"].get("person"), again=b["about"].get("again"), words=b["words"], at=b["made_at"], due=b["about"].get("due"), due_at=b["about"].get("due_at"), seen=b.get("received_at"), taken=b.get("acknowledged_at"), cant=r["key"] in cant) for r in mail if (b := r["body"]) and isinstance(b.get("about"), dict) and b["about"].get("sent_by") == me["person_id"]], week=week(c, me, now))

def draft_on(s, c): return bool(s.get("ai_drafting")) or phones.practice(c).get("drafter") == "on"

def one(x, names):
    """One visit, with everything a device needs to finish it alone."""
    from .areas.visit_yes import stands_at
    v, c = x.v, x.c; ok, why = x.may(); r = {s: next((y["body"] for y in store.worked(c, s, key=q)), None) for s, q in (("brief", x.id), ("aide-tasks", x.pid))}; s = x.scores(); t = x.lib.visit_type(v["visit_type"], v["date"]) if ok or v["visit_type"] in words.VISIT else None; heads = x.vs["heads"]
    lesson = next((y["body"] for y in store.worked(c, "taught", patient=x.pid)), None)
    return dict(id=x.id, lesson=lesson and lesson["question"], patient=x.pid, type=v["visit_type"], name=words.VISIT.get(v["visit_type"], "Visit"), discipline=v["discipline"], date=v["date"], window=v.get("window"), planned=[v.get("planned_start"), v.get("planned_end")], agreed=stands_at(x.c, [x.id]).get(x.id) if v["status"] == "scheduled" else None, status=v["status"], start=v.get("start"), end=v.get("end"), arrived=v.get("arrived"), left_at=v.get("left"), times_changed=v.get("times_changed") or [], note_signed=v.get("note_signed"), held=v.get("held"), may_open=ok, why_not=why, ask=x.ask(), who_may=t and t.data["who_words"], must_have=t and t.data["must_have"], rule=t and dict(version=t.version, starts_on=t.starts_on and str(t.starts_on), source=t.source),
        scored=v["visit_type"] in SCORED, scale=dict(items=V.ITEM, score=V.SCORE, other=NOT_TRIED) if v["visit_type"] in SCORED else None, form=instrument(v, x.lib)[0] if v["visit_type"] in SCORED else None, brief=r["brief"], tasks=r["aide-tasks"] if v["discipline"] == "AIDE" or v["visit_type"] == "AIDE_SUP" else None, entries=[dict(uid=y["record_key"], at=y["body"]["entered_at"], how=y["body"]["how"], text=y["body"]["words"], **{f: y["body"][f] for f in ("key", "instead") if y["body"].get(f)}) for y in x.rows if y["source"] == "visit-entry"],
        versions=[{f: h.get(f) for f in ("id", "entries", "decided", "changes_from", "from_device", "signed_by", "signed_at", "chart_state", "proof_of_arrival", "route", "picked_by", *(["lines"] if model.short(h) else []))} for h in x.vs["all"]], heads=[h["id"] for h in heads], scores=s and {f: s["body"].get(f) for f in ("ten_items", "total", "scored_at", "shown_at", "settled")}, comparison=compare(x) if s and s["body"].get("shown_at") else None, trouble=troubles(x), corrected=mended(x), tells=told_to(x, names))

def in_order(rows):
    """Signed papers on one visit, oldest first. Each one says which it takes the place of, and that's what counts. Two clocks don't agree, and two signatures can come in the same minute."""
    by = {r["key"]: r for r in rows}
    def after(r):
        n = 0
        while r and n < 200: r, n = by.get(r["body"].get("replaces")), n + 1
        return n
    return sorted(rows, key=lambda r: (after(r), r["body"].get("signed_time") or r["body"].get("dated") or "", r["key"]))

def mended(x):
    """The correction that stands on this note, for a page that shows what the note says now."""
    f = x.corrected()
    return f and dict(doc=f["doc"], at=f.get("signed_time") or f["signed_at"], why=f["correction_reason"], text=f["text"])
def told_to(x, names):
    """Who a report from this visit goes to. No nurse on the case means the care manager, and the page says so."""
    n, _ = nurse_for(x); return dict(name=names.get(n) if n else "The patient care manager", nurse=bool(n), me=n == x.me["person_id"])

DROP = {"patients", "visit-entries", "visit-entry", "note-version", "note-line", "note-section", "function-comparison", "chart-activity", "flag-judgment"}
def facts(k, c, pid, names):
    """One chart for the device: every record this person may see, with when FAITH learned it. Money is never in it."""
    role, out, rows = k_me()["role"], {}, people.record_rows(c, pid); out["team"] = team(c, rows, names) if role != "AIDE" else []
    for r in rows:
        if r["source"] in DROP or r["source"] in access.MONEY: continue
        b = {f: v for f, v in access.strip("RN", r["body"]).items() if f not in ("made_up", "patient_id") and v is not None}
        for f in ("staff_id", "prescriber", "taken_by"):
            if b.get(f): b[f + "_name"] = names.get(b[f], b[f])
        out.setdefault(r["source"], []).append(dict(b, key=r["record_key"], learned=str(r["first_known"])[:16], changed=str(r["last_known"])[:16] if r["last_known"] != r["first_known"] else None))
    if role == "AIDE": out["documents"] = [dict({f: v for f, v in b.items() if f not in ("made_up", "patient_id") and v is not None}, key=k_, learned=str(b.get("signed_time") or b.get("signed_at"))[:16]) for k_, b in own_papers(c, k_me(), pid)]
    for s in ("window", "skilled-need-on-a-patient", "need-line", "clock", "mismatch-visit", "mismatch-referral", "reading", "wound") if k_me()["role"] != "AIDE" else ():
        if got := [r for r in store.worked(c, s, pid) if s != "clock" or r["body"]["state"] in ("open", "overdue", "due soon", "can't tell")]: out[s] = [dict(r["body"], key=r["key"]) for r in got]
    return out

def inbox(k, c, visits, names):
    """What's waiting on this person: their own notes first, then what others sent."""
    me, out, off, today = k_me(), [], outage.down(c), k.now(c).date().isoformat(); mail = store.find(c, "message"); mine = {}
    for r in mail:          # what this person wrote back, so the thread still shows it once it's gone
        a = r["body"].get("about") or {}
        if isinstance(a, dict) and a.get("answers") and a.get("sent_by") == me["person_id"]: mine.setdefault(a["answers"], []).append(dict(words=r["body"]["words"], at=r["body"]["made_at"]))
    for v in visits:
        h = [x for x in v["versions"] if x["id"] in v["heads"]]; add = lambda kind, title, says, tone="amber": out.append(dict(kind=kind, title=title, words=says, visit=v["id"], patient=v["patient"], at=v["date"], tone=tone))
        if len(h) > 1: add("two versions", "Two versions of one note", "Both are kept. Pick the one that's right.", "red")
        elif h and h[0]["chart_state"] == "stuck": add("stuck", "A note is stuck on its way to the chart", "Send it again, or place it yourself.", "red")
        elif h and not h[0]["signed_by"]: add("unsigned", "A note isn't signed", f"{v['name']} on {words.short_day(v['date'])}")
        elif not h and v["arrived"] and v["date"] < today and v["status"] != "missed": add("unsigned", "A visit has no note yet", f"{v['name']} on {words.short_day(v['date'])}")
        elif h and h[0]["chart_state"] == "waiting": add("waiting", "A signed note isn't in the chart yet", "The chart isn't answering. " + ("It goes by itself when the chart is back." if (h[0].get("proof_of_arrival") or {}).get("down") else "Place each section when it's back.") if off else "Place each section and tick it.")
    for r in mail:
        b = r["body"]
        if isinstance(b.get("to"), dict) and b["to"].get("person") == me["person_id"]: out.append(dict(kind="message", id=r["key"], title=(b.get("about") or {}).get("kind") or "A message", words=b["words"], patient=r["patient"], visit=(b.get("about") or {}).get("visit"), at=b["made_at"], tone="cyan", seen=b.get("received_at"), taken=b.get("acknowledged_at"), sent_by=(b.get("about") or {}).get("sent_by_name"), due=(b.get("about") or {}).get("due"), here=b.get("delivered_at"), yours=mine.get(r["key"], []), **asked_of_me(c, r["key"], b)))
    for o in cover.offers(c, to=me["person_id"]):
        if o["state"] == "offered": out.append(dict(kind="offer", id=o["key"], title="A visit is offered to you", words=f"{words.VISIT.get(o['visit_type'], 'A visit')}, {words.short_day(o['day'])}{cover.at_time(o)}, in {o.get('town') or o['branch']}", patient=None, visit=None, at=o["at"], tone="violet", about={f: o.get(f) for f in ("day", "start", "end", "town", "minutes", "drive", "seen", "expires", "asked", "branch")} | dict(name=words.VISIT.get(o["visit_type"], "A visit"), discipline=o["discipline"], sent_by=names.get(o["sent_by"]))))
    still = {r["record_key"] for r in c.execute("select record_key from record where source = 'flag-kind' and body->>'quiet' = 'true'").fetchall()}          # a kind that's wrong too often waits on the quiet list (HH-671)
    said = {r["key"] for r in store.find(c, "flag-judgment") if r["body"]["real"]} if still else ()
    for r in store.worked(c, "mismatch-visit"):
        if r["body"]["state"] == "open" and r["body"]["who"] == me["name"] and (r["body"]["flag"] not in still or f"{r['body']['flag']}|{r['key']}" in said): out.append(dict(kind="mismatch", id=r["key"], title=HEADS.get(r["body"]["flag"], "Two parts of the chart don't match"), about=r["body"], words=r["body"]["sentence"], patient=r["patient"], visit=r["body"]["visit"], at=r["body"]["opened_at"], tone="amber"))
    return sorted(out, key=lambda x: str(x["at"]), reverse=True)

def asked_of_me(c, key, b):
    """For a message about something being followed: what's been said back, what was promised, and whether the visit is on hold."""
    it = (b.get("about") or {}).get("item")
    if not it: return {}
    e = line.events(c, key); first = lambda s: next((x["proof"] for x in e if x["stage"] == s), None)
    return dict(item=it, hold=(b.get("about") or {}).get("kind") == "Hold a visit", back=(first("understood") or {}).get("words"), will=first("accepted"), held=next((h["body"]["words"] for h in store.find(c, "visit-hold", (b.get("about") or {}).get("patient")) if h["body"].get("message") == key and not h["body"].get("lifted_at")), None))

def week(c, me, now):
    """This person's visits from Sunday to today, and any later one that's on the schedule already."""
    from datetime import timedelta
    d0 = now.date() - timedelta(days=(now.weekday() + 1) % 7); out = []
    for i in range(7):
        d = d0 + timedelta(days=i); rows = people.on_day(c, d.isoformat(), me["person_id"]); out.append(dict(date=d.isoformat(), visits=[dict(id=r["record_key"], patient=r["patient_id"], who=f"{r['first']} {r['last']}", name=words.VISIT.get(r["body"]["visit_type"]), start=r["body"].get("start"), end=r["body"].get("end"), status=r["body"]["status"]) for r in rows]))
    return out
