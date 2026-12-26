"""One question to a doctor's office about two pages that don't agree (HH-699). Plain code writes it from the two pages, and plain
code checks it again before it goes, also after a person rewrites it. No AI runs here.

A question shows what each page says and where, asks which one to go by, and always allows neither. The two pages stand in the order
they were written and every choice is worded the same way, so nothing in it shows which answer the agency expects.

five() checks five things. If one fails, the question doesn't go and a person rewrites it:
    both pages are quoted, nothing is suggested, neither is a choice, nothing about payment, nothing else to that office is waiting
rules/question-words.csv holds the words it looks for, so a nurse or counsel can read and correct them."""
import csv, functools, os, re
from datetime import date
from . import store
from .engine.needs import pattern
from .reading import packet
from .rules import library
from .rules.dates import day_end, moment

NEITHER = "Neither. Here's what's right:"; NONE = "None of these. Here's what's right:"; LAST = (NEITHER, NONE)          # the second when the choices aren't two pages
BOTH = "Both are right"          # two pages can each be right about their own part, and an office has to be able to say so
BOX = "☐ "
SHORT = 600          # letters. A page or a part of one up to this long is quoted whole
CLOSE = "Please use one of the boxes or your own words, then sign and date it."
CHECKS = ["Both pages are quoted", "Nothing is suggested", "Neither is a choice", "Nothing about payment", "One question at a time"]

# What each check asks. The words name no service, no condition and no hoped-for answer, and they're the same whatever FAITH thinks is wrong. A check that isn't here never goes to an office as a question.
ASK = {"face-to-face": "Which visit, if any, does this home health referral go with?", "homebound": "Which page is right about {name} leaving home?", "order": "Which home health services are right for {name}?",
       "diagnoses": "Which page is right about the reason for home health?", "medicines": "Which list is right today?", "who-signs": "Which page is right about who will follow {name} at home?"}
MORE = "If another page answers this, please send it with your answer."          # on every question, so it says nothing about any of them
ORDER, REST = "Home health referral order", ["Home health referral order", "Hospital discharge summary", "Hospital doctor note", "Visit note from the ordering office", "Office problem list"]
AS_ORDERED = "The ones in the home health referral order"
# Where the second page comes from when a check rests on one page only. A check that isn't here is asked about its own two pages or not at all, because words from any other page wouldn't be about it
OTHER = {"medicines": ["Hospital medicine list", "Office medicine list"], "face-to-face": REST[:2], "diagnoses": REST}
# When the page itself never came there's nothing to compare, so it asks about that page: what kind of request that is, the words, and two choices that weigh the same
GONE = {"face-to-face": ("Record", "Was there a doctor's visit about the reason for this home health referral?", ["There was one, on this date:", "There wasn't one"]),
        "order": ("Order", "Was home health ordered for {name}?", ["It was ordered", "It wasn't ordered"])}
WAY = {"Fax": "by fax", "Portal": "on the portal", "Referral platform": "on the referral platform", "Secure email": "by secure email", "Chart": "in the shared chart", "Phone": "by phone"}

def words_on(day):
    """The words in force that day: [(kind, how a person reads them, what finds them)]."""
    return [(k, w, p) for k, w, start, p in _words() if start <= str(day)[:10]] or [(k, w, p) for k, w, _, p in _words()]
@functools.lru_cache
def _words():
    with open(os.path.join(library.HERE, "question-words.csv"), encoding="utf-8", newline="") as h: return [(r["kind"], r["words"], r["starts_on"], pattern(r["words"])) for r in csv.DictReader(h)]

def flat(t): return " ".join(str(t or "").replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'").split())
def long_day(d):
    if not d: return "no date on it"
    d = date.fromisoformat(str(d)[:10]); return f"{d:%B} {d.day}, {d.year}"
def lower(kind): kind = kind.split(" from the ")[0]; return kind[:1].lower() + kind[1:] if kind[1:2].islower() else kind
def head(d): return f"{d.get('kind') or 'A page'}, {long_day(d.get('dated'))}:"
def finds(kind, text, on="9999"): return next((m[0] for k, _, p in words_on(on) if k == kind and (m := p.search(flat(text).lower()))), None)
def tokens(t): return [w.removesuffix("'s") for w in re.findall(r"[a-z]+(?:['-][a-z]+)*|\d+(?:[.,/:]\d+)*", flat(t).lower())]
def has(text, words): return bool(re.search(rf"(?<!\w){re.escape(words)}(?!\w)", text))

@functools.lru_cache(maxsize=2000)
def _sentences(text):
    """Where each sentence, or each line of a list, starts and ends, and the heading it's under."""
    t, n, out = flat(text), 0, []
    for s in packet.sentences(text or ""):
        if (i := t.find(w := re.sub(r"(?<=\D) \d{1,2}[.)]$", "", flat(s.text)), n)) >= 0: n = i + len(w); out.append((i, n, s.section))          # the next line's number isn't part of this one
    return out
def whole(text, words):
    """The words with the rest of their sentence, so nobody is quoted halfway. None when the page doesn't say them."""
    t, w = flat(text), flat(words); runs = []
    for m in re.finditer(re.escape(w), t) if w else ():
        on = [s for s in _sentences(text) if s[0] < m.end() and s[1] > m.start()]; runs.append(t[min([m.start(), *(a for a, *_ in on)]):max([m.end(), *(b for _, b, _ in on)])])
    return w if w in runs else runs[0] if runs else None
def under(text, words):
    """Everything under the same heading as the words, so a list is quoted as a list."""
    t, l, at = flat(text), _sentences(text), flat(text).find(words); k = next((n for n, x in enumerate(l) if x[0] <= at < x[1]), None)
    if k is None or l[k][2] in ("", "heading", "tick"): return words
    a = b = k
    while a and l[a - 1][2] == l[k][2]: a -= 1
    while b + 1 < len(l) and l[b + 1][2] == l[k][2]: b += 1
    m = re.search(r"\d{1,2}[.)] $", t[:l[a][0]]); return t[m.start() if m else l[a][0]:l[b][1]]
def quote(text, *words):
    """The whole page when it's short, so a quote never picks out the part that makes a point. On a long page, the part the words sit in, or their sentence when that part is too long."""
    t, l = flat(text), [w for w in (whole(text, x) for x in words) if w]; fits = lambda x: len(x) <= SHORT and not finds("payment", x)
    if not l or fits(t): return t if l else None
    return next((x for x in (under(text, l[0]), whole(text, t[min(t.index(w) for w in l):max(t.index(w) + len(w) for w in l)])) if fits(x)), l[0])

def gone(check, docs):
    """Whether the page this check is about never came."""
    kinds = {docs[p["doc_id"]].get("kind") or "" for p in check.get("page") or [] if p.get("doc_id") in docs}
    return not kinds - {ORDER} if check["slug"] == "face-to-face" else check["slug"] == "order" and not kinds and not any("order" in (d.get("kind") or "").lower().split() for d in docs.values())
def askable(check, docs):
    """Whether an office can be asked about this check at all. Nobody asks while the packet is still coming in, because the page may be on its way."""
    return check.get("slug") in ASK and check.get("at_arrival") is not None and len(two_pages(check, docs)) == (1 if gone(check, docs) else 2)

def two_pages(check, docs):
    """The two pages this check rests on, each with its own exact words, oldest first. One page when the other never came. docs: {doc_id: the document}."""
    slug, said, out = check["slug"], {}, []; voice = (check.get("four_voices") or {}).get("order") or {}
    for p in check.get("page") or []: p.get("doc_id") in docs and said.setdefault(p["doc_id"], []).append(p.get("words"))
    def add(i, *words):
        d = docs[i]; w = quote(d.get("text"), *words)
        if w and all(i != x["doc_id"] for x in out): out.append(dict(doc_id=i, kind=d.get("kind") or "A page", dated=d.get("dated"), words=w))
    for i, words in said.items(): add(i, *words)
    if len(out) > 2 and slug != "medicines" and all(x["kind"] != ORDER for x in out[:2]): out = [out[0], next((x for x in out if x["kind"] == ORDER), out[1])]
    out = out[:2]
    for k in REST + ["Referral cover sheet"] if gone(check, docs) else OTHER.get(slug, []):
        for i, d in sorted(docs.items(), key=lambda x: str(x[1].get("dated") or ""), reverse=True):
            if len(out) < (1 if gone(check, docs) else 2) and d.get("kind") == k and all(k != x["kind"] for x in out): add(i, voice.get("says") if voice.get("doc_id") == i else opening(d.get("text")))
    return sorted(out, key=lambda x: (str(x["dated"] or ""), x["doc_id"]))

def opening(text):
    """The first sentence that says something about care, and not who the patient is."""
    l = [s.text for s in packet.sentences(text or "") if s.section not in ("heading", "tick")]; return next((s for s in l if re.search(r"home health|visit|medicine|order|evaluate|nurs|therap", s, re.I)), l[0] if l else None)

def draft(check, docs, name, born=None, sender=None, says=None):
    """The question for one check: what it quotes, the choices, and the exact words that go out. says: the pages a person picked, when they did."""
    slug, alone = check["slug"], gone(check, docs) and len(says or []) < 2; says = says or two_pages(check, docs); start = "We have one question about these two pages in the home health referral."
    if alone: what, ask, choices = GONE[slug]; start = "We have one question about the home health referral. This page came with it."
    else:
        what, ask = "Answer", ASK.get(slug, "Which page is right?"); notes = [s for s in says if "note" in s["kind"].lower()]
        if slug == "face-to-face" and notes: choices = [*(f"The visit in the {lower(s['kind'])}, {long_day(s['dated'])}" for s in notes), "A different visit", "No visit"]          # an order isn't a visit, so its day is never offered as one
        elif slug == "order": choices = [AS_ORDERED, "Different ones", "No home health services"]          # a summary can describe a patient and name no service, so the pages aren't the choices
        else: choices = [f"What the {lower(s['kind'])} says" if len({x["kind"] for x in says}) > 1 else f"What the page dated {long_day(s['dated'])} says" for s in says] + ([BOTH] if slug != "medicines" else [])          # one patient has one list
    ask, choices, born = ask.format(name=name), [*choices, NONE if alone or slug in ("face-to-face", "order") else NEITHER], f"born {long_day(born)}" if born else ""
    lines = [f"About {name}" + (f", {born}" if born else ""), start, *(f"{head(s)}\n“{s['words']}”" for s in says), ask, "\n".join(BOX + c for c in choices), MORE, CLOSE, *([sender] if sender else [])]
    return dict(check=slug, ask=ask, says=says, choices=choices, words="\n\n".join(lines), what=what, alone=alone, names=[x for x in (name, born, sender) if x])

def ours(words, says):
    """The agency's own sentences in a question, without the quotes, the line over each one and the boxes. And whether it has a quote besides these."""
    t = "\n".join(re.sub("[“”]", '"', re.sub("[‘’]", "'", l)) for l in str(words or "").split("\n") if not l.strip().startswith(BOX.strip()))
    for s in says: t = re.sub(r"\s+".join(map(re.escape, f'{head(s)} "{flat(s["words"])}"'.split())), "\n", t)
    more = '"' in t
    for s in says: t = t.replace(f'"{flat(s["words"])}"', '""')          # a page can have a quote inside it, so this one goes first
    return [x for x in re.split(r"(?<=[.?!])\s+|\n+", re.sub(r'(?m)(?:^[^\n"]*:\s*)?"[^"]*"?', "\n", t).lower()) if x.strip()], more

def _quoted(words, says, docs, alone):
    """What's wrong with the quotes, or None."""
    t, bad = flat(words), None
    for s in says:
        d, w = docs.get(s.get("doc_id")) or {}, flat(s.get("words")); full = whole(d.get("text"), w)
        if full is None or f'"{w}"' not in t: return "Words from one of the pages were left out or changed. Put them back exactly."
        if full != w: bad = bad or "A quote stops in the middle of a sentence. Quote the whole sentence."
        elif f'{head(d)} "{w}"' not in t: bad = bad or "Each quote needs its page and its date just above it, the way they were."
    if len({s["doc_id"] for s in says}) < (1 if alone else 2): return "It has to quote two different pages, word for word."
    return bad or ("It has a quote that isn't one of the two pages. Take it out." if ours(words, says)[1] else None)

def _suggested(lines, quoted, known, on):
    """What the agency's own words suggest that the pages don't say, or None."""
    t = re.sub(r"\bwhich (?:[\w']+ ){1,4}(?:is|are) right\b", " ", " \n ".join(lines)); lead = finds("leading", t, on)
    if lead: return f"“{lead}” tells the office which answer you want."
    named = next((m[0] for k, _, p in words_on(on) if k in ("service", "diagnosis", "medicine") for m in p.finditer(t) if not has(quoted, m[0])), None); code = next((m[0].upper() for m in re.finditer(r"(?<!\w)[a-z]\d\d(?:\.\w{1,4})?(?!\w)", t) if not has(quoted, m[0])), None)
    if named: return f"“{named}” isn't in either quote. Quote the page that says it, or take it out."
    if code: return f"“{code}” looks like a diagnosis code, and it isn't in either quote."
    odd = next((w for w in tokens(t) if not {w, w + "s", w.removesuffix("s")} & known), None)
    return odd and (f"“{odd}” isn't in either quote. Take it out." if odd[0].isdigit() else f"“{odd}” isn't in either quote, and FAITH doesn't know it as an everyday word. Use the pages' own words or plainer ones.")

def five(words, says, choices, docs, waiting=(), on="9999", names=(), alone=False):
    """The five checks, in order: [{name, ok, why}]. docs holds the pages themselves, waiting the other questions this office hasn't answered. alone: one page never came.
    names: who it's about, when they were born, who signed it and who it's for. Nobody's name or job is read as a suggestion, so an intake nurse can sign one."""
    lines, t, quoted = ours(words, says)[0], flat(words), " ".join(flat(s.get("words")) for s in says).lower(); choices = [flat(c) for c in choices]
    for n in sorted((flat(x).lower() for n in names if n for x in n.split("\n")), key=len, reverse=True): lines = [flat(l).replace(n, " ") for l in lines]
    known = {x for k, w, _ in words_on(on) if k == "plain" for x in w.split("/")} | set(tokens(" ".join([quoted, *map(str, names), *(d.get("kind") or "" for d in docs.values())])))
    paid = [l for l in lines if finds("payment", l, on) or finds("payment outside a quote", l, on)]; money = finds("payment", t, on) or paid and finds("payment outside a quote", paid[0], on)          # a sentence about payment has to go as it is, so nothing else is said about it
    boxes = [flat(l.strip().removeprefix(BOX.strip())) for l in str(words or "").split("\n") if l.strip().startswith(BOX.strip())]
    bad = [_quoted(words, says, docs, alone), _suggested([l for l in lines if l not in paid], quoted, known, on),
        f"The last choice has to be “{next((x for x in LAST if x in choices), NEITHER)}”" if not choices or choices[-1] not in LAST or choices[-1:] != boxes[-1:] else "Every choice has to stay, in the same words. Nothing can be added or taken away." if boxes != choices else None,
        money and f"“{money}” is about payment. Take it out, or quote other words.", "That office still has a question about this patient. This one goes when they've answered." if waiting else None]
    good = ["One page never came, so it quotes the page that did." if alone else "Each page's own words are in it, with its name and date.", "It says nothing about care that the pages don't.", "The office can say none of the choices is right.", "No word about payment, a plan or a claim.", "Nothing else about this patient is waiting on that office."]
    return [dict(name=n, ok=not b, why=b or g) for n, b, g in zip(CHECKS, bad, good)]

# Who gets it, and how
def offices(c, ref):
    """The offices on a referral, each with the person to ask and the way that office takes a question."""
    out = []
    for who in (ref.get("ordering_practitioner"), ref.get("following_practitioner")):
        d = who and store.get(c, "practitioners", who); o = d and store.get(c, "referral-offices", d["office_id"])
        if o and all(x["person"] != who for x in out): out.append(dict(office=o["office_id"], office_name=o["name"], office_kind=o["kind"], way=o["route"], contact=o.get("contact"), person=who, person_name=d["name"], title=d.get("title"), writes=who == ref.get("ordering_practitioner")))
    o = store.get(c, "referral-offices", ref.get("office_id"))
    if o and all(x["office"] != o["office_id"] for x in out): out.insert(0, dict(office=o["office_id"], office_name=o["name"], office_kind=o["kind"], way=o["route"], contact=o.get("contact"), person=None, person_name=o.get("contact"), title=None, writes=False))
    return out

def right_office(slug, found):
    """The note about a visit is asked of whoever sent it. Anything about today's orders goes to the doctor who can still write them: a hospital's doctor stops when the patient leaves."""
    writer = next((o for o in found if o["writes"]), found[0] if found else None); after = next((o for o in found if not o["writes"] and o["person"]), None)
    return after if after and writer and slug != "face-to-face" and writer["office_kind"] == "Hospital" else writer

def asked_of(b): o = b.get("asked_of") or {}; return o if isinstance(o, dict) else dict(office_name=o)
def open_ones(rows, to=None):
    """The questions still waiting on an answer. to: only that office's, whichever desk asked them."""
    return [r for r in rows if r["body"].get("sent_at") and not r["body"].get("answered_at") and (not to or to["office"] == asked_of(r["body"]).get("office") or to["office_name"] == asked_of(r["body"]).get("office_name"))]

def answered_before(rows, slug, says):
    """The same question is never asked twice to get a different answer (HH-153)."""
    same = {(s["doc_id"], flat(s["words"])) for s in says}
    return next((r for r in rows if r["body"].get("answered_at") and slug in (r["body"].get("checks") or []) and {(s["doc_id"], flat(s["words"])) for s in r["body"]["says"]} == same), None)

def send(c, patient, referral, q, to, me, now, due=None, visit_due=None):
    """Writes the question down as sent. It's a stand-in: nothing leaves FAITH."""
    due = next((d for d in (due, visit_due) if d and moment(d) > now), None) or day_end(now).isoformat(timespec="minutes")          # one that goes out late is wanted the same day
    return store.put(c, "outside-request", None, dict(what=q.get("what", "Answer"), asked_of={k: to[k] for k in ("office", "office_name", "person", "person_name")}, ways_tried=[dict(way=to["way"], to=to["office_name"], at=now.isoformat(), proof="A stand-in. Nothing left FAITH")], who_got_it="Not known yet",
        still_owed="An answer: " + q["ask"], our_owner=dict(id=me["person_id"], name=me["name"], seat=me["role"]), clock=dict(rule="An answer the same day, and before the first visit when it can be", due=due, latest_useful=visit_due), next_try=dict(at=due, way=to["way"]),
        waiting_costs=dict(patient="The first visit goes ahead without it", rules="The gap stays open and holds the claim", money="Not shown here"), which_system_owns_it="FAITH", patient=patient, referral=referral, checks=[q["check"]], about=q["ask"],
        says=[dict(doc_id=s["doc_id"], words=s["words"]) for s in q["says"]], choices=q["choices"], words=q["words"], sent_at=now.isoformat()), patient, why="Asked an office one question")

def ticked(text): return str(text or "").startswith("They ticked “")
def theirs(text): return text if ticked(text) else f"“{text}”"          # their words go in quotes, and what FAITH writes about a tick doesn't
READS = ["order", "diagnoses", "homebound", "who-signs"]          # what an office says can meet these. The others need the page itself, and close when it comes
def cant_meet(slug, choice, own, signed):
    """Why an answer can't meet the check, or None when it can. Then a person says whether it does."""
    if slug not in READS: return "This check needs the page itself, so it closes when that comes in."
    if not signed: return "Nobody signed it. Write down the signed copy when it comes."
    if slug == "order" and not own and choice != AS_ORDERED: return "They ticked a choice and ordered nothing, so the order hasn't changed."
    if slug == "homebound" and any("out" in s["says"] for s in packet.leaving(own)): return "Their words say the patient goes out, so the clinician has to settle it."

def answer(c, key, b, choice, own, who, signed, meets, now, count):
    """What came back. It joins the patient's record as a page of its own, with the office's words and nobody else's. meets: the checks a person says it settles."""
    pid = b["patient"]; doc = f"{pid}-Q{count}"; said = own or f"They ticked “{choice}” and wrote nothing."
    store.put(c, "documents", doc, dict(doc_id=doc, patient_id=pid, kind="Answer from the office", dated=now.date().isoformat(), known_at=now.isoformat(), author=who, signed_at=now.date().isoformat() if signed else None, text=said, answers=key, made_up=True), pid, why="An office answered")
    store.put(c, "outside-request", key, dict(answered_at=b.get("answered_at") or now.isoformat(), answer=b.get("answer") or own or None, who_got_it=who, still_owed="Nothing" if meets else "Something that meets the check", closed_by=dict(what=said, picked=choice, doc_id=doc, at=now.isoformat(), settles=meets)), pid, why="An office answered")
    return doc
