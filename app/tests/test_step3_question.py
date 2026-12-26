"""Step 3: the four referral review boards (RF01 to RF04) and the one question to a doctor's office (HH-651 to 654 as a person sees them, HH-698, HH-699).
# parallel: 2"""
import html, re
import pytest
from faith import access, db, engine, question as q, store
from faith.areas.referral_review import SLUGS, cut

SIGNED = "Samuel Birchwater, intake nurse\nHeron Nursing Care"
RID, PID = "RFL-MU-0001", "MU-0001"; R = f"/referrals/{RID}"
def raw(r): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.get_data(as_text=True))))
def seen(r):
    """What's on the page itself, without the dialogs that open over it."""
    r = r.get_data(as_text=True); return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<dialog.*?</dialog>", "", r, flags=re.S))))
def clock(p, day, time): p.post("/clock", day=day, time=time)
def worked(a, kind, pid=None):
    engine.ensure(a)
    with db.connect(a, "owner") as c: return {r["key"]: r["body"] for r in store.worked(c, kind, pid)}
def eyes(a):
    """The founder's own connection, which stops at the agency's clock the way every page does. The owner's sees tomorrow's pages too."""
    with db.connect(a, "owner") as c: me = c.execute("select person_id from person where login = 'cody'").fetchone()["person_id"]
    return db.as_person(a, me)
def packet(c, pid): return {r["key"]: r["body"] for r in store.find(c, "documents", pid) if not r["body"].get("visit_id")}
def the_draft(a, slug="order", rid=RID, pid=PID):
    check = dict(worked(a, "referral-check", pid)[f"{rid}-{slug}"], slug=slug)
    with eyes(a) as c: docs, p = packet(c, pid), store.get(c, "patients", pid)
    return q.draft(check, docs, f"{p['first']} {p['last']}", p.get("birth_date"), SIGNED), docs
def another(a, cody, slug):
    """A question nobody has asked yet: its address and its office. Each test takes its own, because an answer stays."""
    clock(cody, "2026-06-15", "23:59"); url = next(u for u in re.findall(r'href="(/referrals/RFL-[^"]+/question/[^"?]+)"', cody.text("/referrals/questions?all=yes")) if u.endswith("/" + slug) and RID not in u); return url, url.split("/")[2], re.search(r'name="to" value="([^"]+)"', cody.text(url))[1]
def failed(five): return [z["name"] for z in five if not z["ok"]]
@pytest.fixture
def ruth(cody):
    """The afternoon Ruth's packet came in, before anyone decided."""
    clock(cody, "2026-05-04", "17:30"); return cody

# HH-699, the question itself
def test_HH_699_each_of_the_five_checks_stops_what_it_is_for(a, ruth):
    """One change at a time to a good question. Only the check it's about may say no, and it says so for the right word."""
    d, docs = the_draft(a); w = d["words"]; one, two = (s["words"] for s in d["says"]); more = lambda s: w.replace("\n\n" + q.CLOSE, f"\n\n{s}\n\n{q.CLOSE}")
    def stopped(words, check, why="", **kw):
        l = [z for z in q.five(words, **{**dict(says=d["says"], choices=d["choices"], docs=docs, names=d["names"]), **kw}) if not z["ok"]]; assert words != w or kw; assert [z["name"] for z in l] == [q.CHECKS[check]] and why in l[0]["why"], (words[-400:], l)
    assert failed(q.five(w, d["says"], d["choices"], docs, names=d["names"])) == []
    half = " ".join(one.split()[3:9]); stopped(w.replace(one, one.replace("small", "large")), 0, "left out or changed"); stopped(w.replace(one, half), 0, "middle of a sentence", says=[dict(d["says"][0], words=half), d["says"][1]]); stopped(w, 0, "two different pages", says=[d["says"][0]] * 2)
    stopped(w.replace("May 2, 2026:", "May 3, 2026:"), 0, "its page and its date"); stopped(re.sub(r"(?m)^Hospital discharge summary, .*:\n", "", w), 0, "its page and its date"); stopped(more("“She needs care for the incision.”"), 0, "isn't one of the two pages")
    for new, word in (("Does she have asthma?", "asthma"), ("Would she like a respiratory therapist?", "therapist"), ("Is a PICC line in?", "picc"), ("Is she on lisinopril?", "lisinopril"), ("Is it warfarin?", "warfarin"), ("Was it a knee repair?", "knee repair"), ("Did she have a heart attack?", "heart attack"), ("Is it apixaban 5 mg?", "5"),
                      ("Was the order meant for May 20?", "20"), ("Is it I10?", "I10"), ("Does she need oxygen?", "need"), ("Is it a nurse twice a week?", "nurse"), ("Is it therapy three times a week?", "three times")): stopped(more(new), 1, f"“{word}”")
    for lead, word in (("Please confirm the first page.", "confirm"), ("Should we use the discharge summary?", "should"), ("The order is wrong.", "wrong"), ("Please add it.", "add"), ("The order looks out of date.", "looks"), ("The order seems incomplete.", "incomplete"), ("Kindly pick the first one.", "pick the"), ("Did you mean to leave it off?", "did you mean"),
                       ("Surely it's the first page.", "surely"), ("The visit has to be sooner.", "has to"), ("The first page is right.", "page is right"), ("We hope it's the first one.", "hope")): stopped(more(lead), 1, word)
    stopped(w.replace(q.NONE, "Something else"), 2, "The last choice"); stopped(w.replace(q.BOX + q.NONE, ""), 2, "The last choice"); stopped(w.replace(q.BOX + d["choices"][1] + "\n", ""), 2, "Every choice has to stay"); stopped(w.replace(q.BOX + q.NONE, q.BOX + "What the visit nurse says\n" + q.BOX + q.NONE), 2, "Every choice has to stay"); stopped(w, 2, choices=d["choices"][:2])
    for money, word in (("Medicare needs this.", "medicare"), ("We can't bill without it.", "bill"), ("This holds the claim.", "claim"), ("The payer asked.", "payer"), ("We won't be reimbursed.", "reimbursed"), ("The plan won't cover this as written.", "cover"), ("This isn't covered.", "covered"), ("CMS will look at this.", "cms"), ("There's a financial side to this.", "financial"),
                        ("This is for prior approval.", "approval"), ("There's a penalty if it's late.", "penalty"), ("It's cash either way.", "cash"), ("It should be paid.", "paid")): stopped(more(money), 3, f"“{word}”")
    stopped(w, 4, waiting=[1])

def test_HH_699_every_question_the_code_writes_passes_and_leans_no_way(a, cody):
    """Every open check an office can be asked about, for all the referrals the agency has taken in. One check always asks the same thing, whatever FAITH thinks is wrong with it."""
    clock(cody, "2026-06-15", "23:59"); n = 0; checks = worked(a, "referral-check"); going = {k for k, b in worked(a, "referral").items() if b["status"] in ("waiting", "accepted")}; patients = {}; asks = {}; short = []
    with eyes(a) as c:
        names = {r["key"]: r["body"] for r in store.find(c, "patients")}
        for key, b in checks.items():
            slug = key.split("-", 3)[3]; b = dict(b, slug=slug)
            if b["result"] == "met" or slug not in q.ASK or b["referral"] not in going or b["at_arrival"] is None: continue
            pid = key.split("-", 1)[1][:7]; docs = patients.get(pid) or patients.setdefault(pid, packet(c, pid)); p = names[pid]
            if not q.askable(b, docs): assert b["goes_to"] != "Office", key; continue
            name = f"{p['first']} {p['last']}"; d = q.draft(b, docs, name, p.get("birth_date"), SIGNED); five = q.five(d["words"], d["says"], d["choices"], docs, names=d["names"], alone=d["alone"]); n += 1; assert failed(five) == [], (key, [z for z in five if not z["ok"]], d["words"])
            asks.setdefault((slug, d["alone"]), set()).add(d["ask"].replace(name, "NAME")); assert d["choices"][-1] == (q.NONE if slug in ("face-to-face", "order") or d["alone"] else q.NEITHER) and b["why"] not in d["words"], "what FAITH makes of it never goes out"
            for s in d["says"]: assert q.flat(s["words"]) in q.flat(docs[s["doc_id"]]["text"]) and q.whole(docs[s["doc_id"]]["text"], s["words"]) == q.flat(s["words"]), key
            if d["alone"]: short.append(key); assert not any("note" in x["kind"].lower() and "Missed" not in x["kind"] for x in docs.values()) and len(d["says"]) == 1; continue
            assert len(d["says"]) == 2 and [s["dated"] for s in d["says"]] == sorted(s["dated"] for s in d["says"]), "two pages, in the order they were written"
            if slug == "face-to-face": assert d["choices"][-3:-1] == ["A different visit", "No visit"] and not any("order" in x for x in d["choices"]), "an order isn't a visit"
            elif slug == "order": assert d["choices"][:3] == [q.AS_ORDERED, "Different ones", "No home health services"] and d["says"][0]["words"] in d["words"]
            else: assert (q.BOTH in d["choices"]) == (slug != "medicines") and len({re.sub(r"(What the ).*( says)", r"\1*\2", x) for x in d["choices"][:2]}) == 1, d["choices"]
    print(f"{n} questions, {len(short)} of them for a page that never came"); assert n >= 50 and all(len(x) == 1 for x in asks.values()), asks

def test_HH_699_a_long_page_is_quoted_by_its_part_and_never_halfway():
    list_ = "Hospital Discharge Summary\n\nDIAGNOSES:\n1. Heart failure with fluid in the lungs\n2. Type 2 diabetes with an ulcer on the right foot\n3. High blood pressure\n\nHOSPITAL COURSE:\n" + "She was given medicine for the fluid and walked with help each day. " * 12
    got = q.quote(list_, "Type 2 diabetes with an ulcer"); assert got.startswith("1. Heart failure") and got.endswith("High blood pressure") and got in q.flat(list_), got
    assert q.whole(list_, "given medicine for") == "She was given medicine for the fluid and walked with help each day." and q.whole(list_, "given insulin") is None
    assert q.quote("Seen for hip pain. She walks with help.", "hip pain") == "Seen for hip pain. She walks with help.", "a short page is quoted whole"

def test_HH_699_one_question_at_a_time_and_the_answer_frees_the_next(a, ruth):
    ask = lambda s: f"{R}/question/{s}"; page = ruth.get(ask("order")); assert page.status_code == 200
    for w in ("Five checks before it goes", "5 of 5", "Which home health services are right for Ruth Ellingsworth?", "The ones in the home health referral order", "Different ones", "None of these. Here's what's right:", "Nothing leaves FAITH"): assert w in seen(page), w
    to = re.search(r'name="to" value="([^"]+)"', page.get_data(as_text=True))[1]
    r = ruth.post(ask("order") + "/send", to=to); assert r.status_code == 302; sent = r.headers["Location"]; key = sent.split("request=")[1]
    with db.connect(a, "owner") as c: b = store.get(c, "outside-request", key)
    assert b["asked_of"]["office"] == to and b["sent_at"].startswith("2026-05-04T17:3") and not b.get("answered_at") and "Nothing left FAITH" in b["ways_tried"][0]["proof"] and b["choices"][-1] == q.NONE and all(s["words"] in b["words"] for s in b["says"])
    second = ruth.get(ask("medicines") + f"?to={to}"); assert "4 of 5" in seen(second) and "still has a question about this patient" in seen(second)
    r = ruth.post(ask("medicines") + "/send", to=to); assert r.status_code == 409 and "It didn't go" in seen(r)
    assert ruth.post(ask("order") + "/send", to=to).headers["Location"] == sent, "pressing Send twice still sends one"
    with db.connect(a, "owner") as c: assert len(store.find(c, "outside-request", PID)) == 1
    assert "Asked" in seen(ruth.get(f"{R}/checks?check=order")) and "1 waiting" in seen(ruth.get("/referrals/questions"))
    clock(ruth, "2026-05-04", "18:10"); own = "Add nursing twice a week for the incision. Keep the therapy."
    ruth.post(ask("order") + "/answer", request=key, choice=q.NONE, who="Dr. Jessamy"); assert "Waiting" in seen(ruth.get(sent)), "neither needs their own words"
    ruth.post(ask("order") + "/answer", request=key, choice=q.NONE, own=own, who="Dr. Jessamy", signed="yes", meets="yes")
    t = seen(ruth.get(sent)); assert own in t and "Answered" in t and "Dr. Jessamy" in t
    with db.connect(a, "owner") as c: b = store.get(c, "outside-request", key); page = store.get(c, "documents", b["closed_by"]["doc_id"])
    assert b["answer"] == own and page["text"] == own and page["signed_at"] == "2026-05-04" and page["answers"] == key and page["kind"] == "Answer from the office"
    r = ruth.get(f"{R}/checks?check=order"); h = r.get_data(as_text=True); assert own in seen(r) and "Settled by" in seen(r) and set(re.findall(r'data-open="([^"]+)"', h)) <= set(re.findall(r'<dialog[^>]* id="([^"]+)"', h)), "the check shows what they answered, and every page opens"
    assert ruth.post(ask("medicines") + "/send", to=to).status_code == 302, "the next one goes once they've answered"
    ruth.post(ask("order") + "/answer", request=key, choice=q.NONE, own="Something else", who="x", signed="yes", meets="yes")
    with db.connect(a, "owner") as c: assert store.get(c, "outside-request", key)["answer"] == own, "an answer is never written over"

def test_HH_699_an_answer_only_closes_the_check_when_it_meets_it(a, cody):
    """A tick, a "call me" and an unsigned note are answers, and none of them is an order. Each stays on the record in the office's words, and what FAITH writes about a tick is never put in quotes as theirs."""
    ask, rid, to = another(a, cody, "order"); pid = rid[4:]; clock(cody, "2026-06-16", "09:00"); sent = cody.post(ask + "/send", to=to).headers["Location"]; key = sent.split("request=")[1]
    with db.connect(a, "owner") as c: b = store.get(c, "outside-request", key); tick = next(x for x in b["choices"] if "order" not in x); assert b["clock"]["due"] == b["next_try"]["at"] == "2026-06-16T23:59", "asked late, so it's wanted the same day"
    def say(at, **v): clock(cody, "2026-06-16", at); cody.post(ask + "/answer", request=key, who="Dr. Jessamy", **v); return seen(cody.get(sent)), worked(a, "referral-check", pid)[f"{rid}-order"]["result"]
    t, r = say("09:10", choice=tick, signed="yes"); assert "Save the answer" in t and r == "not met", "a person has to say whether it meets the check"
    t, r = say("09:15", choice=tick, signed="yes", meets="yes"); assert r == "not met" and "The order is still open" in t and f"They ticked “{tick}” and wrote nothing." in t and f"“They ticked" not in t and "“They ticked" not in seen(cody.get(f"/referrals/{rid}/checks?check=order"))
    with db.connect(a, "owner") as c: b = store.get(c, "outside-request", key); assert b["answer"] is None and b["closed_by"]["settles"] == [] and b["closed_by"]["picked"] == tick
    t, r = say("09:20", own="Please call me about this on Monday.", signed="yes", meets="no"); assert r == "not met" and "“Please call me about this on Monday.”" in t
    nurse = "Add skilled nursing twice a week for the incision. Keep the therapy."; t, r = say("09:25", own=nurse, meets="yes"); assert r == "not met" and "Not signed" in t, "nobody signed it, so it orders nothing"
    t, r = say("09:30", own=nurse, signed="yes", meets="yes"); assert r == "met" and "This check is met now" in t and all(x in t for x in (tick, "call me about this", nurse)), "everything they sent is still there"
    with db.connect(a, "owner") as c: b = store.get(c, "outside-request", key); pages = [r["body"] for r in store.find(c, "documents", pid) if r["body"].get("answers") == key]
    assert len(pages) == 4 and b["answered_at"].startswith("2026-06-16T09:15") and b["closed_by"]["settles"] == ["order"]
    for slug, choice, own, signed, no in (("order", q.AS_ORDERED, "", True, False), ("face-to-face", "A different visit", "I saw her May 1.", True, True), ("homebound", q.NONE, "She drives herself to work every day.", True, True), ("homebound", q.NONE, "She only leaves with help, and rarely.", True, False), ("diagnoses", q.NONE, "Heart failure.", False, True)): assert bool(q.cant_meet(slug, choice, own, signed)) == no, (slug, own)

def test_HH_699_another_desks_question_to_that_office_counts_too(a, cody):
    ask, rid, to = another(a, cody, "face-to-face")
    with eyes(a) as c: store.put(c, "outside-request", "OR-OTHER", dict(patient=rid[4:], what="Order", asked_of=dict(office=to, office_name="Their office"), sent_at="2026-06-15T17:10:00", words="Please sign the plan of care."), rid[4:], why="An orders clerk asked")
    t = seen(cody.get(ask)); assert "4 of 5" in t and "still has a question about this patient" in t; assert cody.post(ask + "/send", to=to).status_code == 409

def test_HH_699_nobody_is_asked_while_the_packet_is_still_coming_in(a, cody):
    """The page may be on its way, so the office isn't asked for it yet. An hour later it can be."""
    clock(cody, "2026-05-04", "17:00"); soon = [k for k, b in worked(a, "referral-check").items() if b["at_arrival"] is None and b["goes_to"] == "Office" and b["result"] != "met" and k.endswith("face-to-face")]; assert soon
    rid = soon[0].removesuffix("-face-to-face"); url = f"/referrals/{rid}/question/face-to-face"; t = seen(cody.get(url)); assert "Not yet" in t and "still coming in" in t and url not in cody.text("/referrals/questions?all=yes") and cody.post(url + "/send").status_code == 403
    clock(cody, "2026-05-04", "18:10"); assert "5 of 5" in seen(cody.get(url)) and url in cody.text("/referrals/questions?all=yes")

def test_HH_699_an_intake_nurse_can_sign_and_send_one(a, staff, cody):
    """The nurse's own job title isn't a suggestion that nursing is needed."""
    clock(cody, "2026-06-15", "23:59"); nurse = staff("Intake nurse", "North"); t = seen(nurse.get("/referrals/questions")); assert "Ready to ask" in t
    url = next(u for u in re.findall(r'href="(/referrals/RFL-[^"]+/question/[^"?]+)"', nurse.text("/referrals/questions")) if RID not in u); t = seen(nurse.get(url)); assert "5 of 5" in t and "intake nurse" in t
    r = nurse.post(url + "/send", to=re.search(r'name="to" value="([^"]+)"', nurse.text(url))[1]); assert r.status_code == 302 and "What came back" in seen(nurse.get(r.headers["Location"]))

def test_HH_699_the_server_checks_again_after_a_person_rewrites_it(a, ruth):
    url = f"{R}/question/face-to-face"; d, docs = the_draft(a, "face-to-face"); to = re.search(r'name="to" value="([^"]+)"', ruth.text(url))[1]
    def count():
        with db.connect(a, "owner") as c: return len(store.find(c, "outside-request", PID))
    n = count()
    for bad in (d["words"] + "\nPlease confirm it was May.", d["words"] + "\nThe claim is waiting.", d["words"].replace(q.NONE, ""), "Which one?"): r = ruth.post(url + "/send", to=to, words=bad); assert r.status_code == 409 and "It didn't go" in seen(r), bad
    said = dict(page1=d["says"][0]["doc_id"], said1="Seen in person for the hip twice.", page2=d["says"][1]["doc_id"], said2=d["says"][1]["words"]); r = ruth.post(url + "/send", to=to, **said); assert r.status_code == 409 and "left out or changed" in seen(r), "words nobody wrote can't be quoted"
    assert count() == n and ruth.post(url + "/check", to=to, words=d["words"].replace("We have one question", "We have one short question")).status_code == 200

def test_HH_699_what_a_payer_or_the_patient_can_answer_never_goes_to_the_office(ruth):
    for s in ("payer", "other-care"):
        t = seen(ruth.get(f"{R}/question/{s}")); assert "What goes out" not in t and ruth.post(f"{R}/question/{s}/send").status_code == 403, s

def test_HH_699_a_question_never_quotes_a_page_that_says_nothing_about_it(a, cody):
    """When the record that disagrees isn't one of the office's pages, it goes to our own clinician and not to the office."""
    clock(cody, "2026-06-15", "23:59"); n = 0
    for key, b in worked(a, "referral-check").items():
        slug = key.split("-", 3)[3]
        if slug != "homebound" or b["result"] == "met" or n == 5: continue
        with eyes(a) as c: docs = packet(c, key[4:11])
        if len({p["doc_id"] for p in b["page"]} & set(docs)) == 2: continue
        n += 1; assert not q.askable(dict(b, slug=slug), docs); t = seen(cody.get(f"/referrals/{key[:11]}/question/{slug}")); assert "This one isn't for the office" in t and cody.post(f"/referrals/{key[:11]}/question/{slug}/send").status_code == 403, key
    assert n == 5

# HH-651 to 654, as a person sees them
def test_HH_651_ruth_has_four_voices_with_a_source_and_a_date(a, ruth):
    items = {b["check"]: b for b in worked(a, "mismatch-referral", PID).values()}; assert "order" in items
    r = ruth.get(f"{R}/voices?check=order"); t = seen(r); v = items["order"]["four_voices"]
    for title in ("Documentation", "Order", "Clinician", "Twins"): assert title in t
    for name, b in v.items(): assert (b.get("blank") or b["says"]).split("\n")[0][:60] in t and (b.get("blank") or b["from"] in t), name
    assert "Blank" in t and "Nothing is guessed" in t, "a missing voice shows as missing"
    assert "PT, OT" not in t and "None" not in re.findall(r"\bNone\b", t)

def test_HH_652_and_653_one_sentence_one_owner_and_quiet_when_they_agree(a, ruth):
    clock(ruth, "2026-05-04", "17:10"); items = {b["check"]: b for b in worked(a, "mismatch-referral", PID).values()}; checks = {k.split("-", 3)[3]: b for k, b in worked(a, "referral-check", PID).items()}
    for s, b in items.items():
        t = seen(ruth.get(f"{R}/voices?check={s}")); assert t.count(b["sentence"]) >= 1 and "can settle it" in t and b["who"] in t, s
    good = next(s for s in SLUGS if checks[s]["result"] == "met" and s not in items); assert "The voices agree" in seen(ruth.get(f"{R}/voices?check={good}"))

def test_HH_654_the_familys_words_are_their_own_line_for_ten_patients(a, cody):
    clock(cody, "2026-06-15", "23:59"); items = {}
    for k, b in sorted(worked(a, "mismatch-referral").items()): items.setdefault(k[4:11], b)
    assert len(items) >= 10
    for i, (pid, b) in enumerate(list(items.items())[:10]):
        words = f"She told me it's nothing like that, and I'm with her every day. Number {i}."; url = f"/referrals/RFL-{pid}"
        before = {k: x["four_voices"] for k, x in worked(a, "mismatch-referral", pid).items()}
        cody.post(url + "/family", check=b["check"] or "first-visit", who="Her daughter", words=words); r = cody.get(f"{url}/voices?check={b['check'] or 'first-visit'}"); t = seen(r)
        at = t.index("The patient and family"); assert t.count(words) == 1 and t.index(words) > at and b["sentence"].split(".")[0] in t and "Her daughter" in t[at:], pid
        assert {k: x["four_voices"] for k, x in worked(a, "mismatch-referral", pid).items()} == before, "no other voice picked it up"

def test_HH_654_what_the_family_told_our_nurse_is_never_the_nurses_finding(a, cody):
    clock(cody, "2026-06-15", "23:59"); there = {b["patient"] for b in worked(a, "mismatch-referral").values() if b.get("patient")} | {k[4:11] for k in worked(a, "mismatch-referral")}; own = "Leaving home takes the help of another person and a walker, and she has to rest after 20 feet."; hers = "Her daughter says she drives herself to the store most days."
    with eyes(a) as c:
        pid, note = next((r["patient"], r["body"]) for r in store.find(c, "documents") if r["body"].get("visit_id") and r["body"]["kind"].startswith("Visit note") and r["patient"] not in there and store.get(c, "referrals", "RFL-" + r["patient"]))
        store.put(c, "documents", f"{pid}-DX", dict(note, doc_id=f"{pid}-DX", dated="2026-06-15", known_at="2026-06-15T20:00", text=f"{own}\n{hers}"), pid, why="A visit note")
    b = worked(a, "mismatch-referral", pid)[f"RFL-{pid}-homebound_contradicted"]; assert b["four_voices"]["clinician"]["says"] == own and b["family"]["says"] == hers
    t = seen(cody.get(f"/referrals/RFL-{pid}/voices?check=homebound")); voices, _, family = t.partition("The patient and family"); assert own in voices and hers not in voices.split("Twins")[0] and f"“{hers}” The family, in the visit note" in family and "{'" not in t and "'says'" not in t

def test_HH_651_a_cut_quote_shows_that_the_page_goes_on():
    page = "Medicines at discharge: apixaban 2.5 mg twice a day; lisinopril 10 mg daily. She tires"
    assert cut("Medicines at discharge: apixaban 2.5 mg twice a day", page) == "Medicines at discharge: apixaban 2.5 mg twice a day..." and cut("lisinopril 10 mg daily", page) == "lisinopril 10 mg daily" and cut("She tires", page) == "She tires" and cut("The rule", None) == "The rule"

# HH-698
def test_HH_698_every_gap_has_an_owner_and_a_deadline_and_none_blocks_the_visit(a, ruth):
    checks = {k.split("-", 3)[3]: b for k, b in worked(a, "referral-check", PID).items()}; gaps = [s for s in SLUGS if checks[s]["result"] != "met"]; assert len(gaps) >= 3
    for s in gaps:
        t = seen(ruth.get(f"{R}/checks?check={s}")); assert checks[s]["why"] in t and "Who has it" in t and re.search(r"Needed (Right away|Today|Tomorrow|Was due|May \d)", t), s
    t = seen(ruth.get(f"{R}/checks")); assert f"{10 - len(gaps)} of 10 met" in t and f"{len(gaps)} open" in t and all(checks[s]["question"] in t for s in SLUGS)
    only = seen(ruth.get(f"{R}/checks?open=yes")); assert all(checks[s]["question"] in only for s in gaps)
    t = seen(ruth.get(f"{R}/decision")); assert "Open checks don't hold up care" in t and "the first visit can still happen on time" in t and "prevent" not in t

def test_HH_698_the_clock_counts_down_on_its_own_page(a, ruth):
    """To the minute, from the time the engine says the first visit is due."""
    from faith.rules.dates import moment
    ref = worked(a, "referral", PID)[RID]; due = moment(ref["first_visit_due"]["at"]); now = moment("2026-05-04T17:30"); left = int((due - now).total_seconds() // 3600)
    t = seen(ruth.get(f"{R}/clock")); assert f"{left}h" in t and "First visit due" in t and "The clock stops here" not in t and "Referral received" in t and ref["first_visit_due"]["words"].rstrip(".") in t
    clock(ruth, "2026-05-06", "10:00"); t = seen(ruth.get(f"{R}/clock")); assert "First visit made" in t and "The clock stops here" in t and "late" not in t.lower().split("the rule")[0]
    ruth.post(f"{R}/review", why="Too late to ask"); clock(ruth, "2026-05-04", "17:30"); ruth.post(f"{R}/review", why="Please look before tonight."); assert "A manager was asked" in seen(ruth.get(f"{R}/clock")) and re.search(r"Manager review Asked", seen(ruth.get(f"{R}/decision")))

def test_HH_698_the_hours_count_from_the_moment_the_rule_names(a, cody):
    """The referral, the day she's home, or the day the order gives. Hours nobody can count aren't shown as if someone had."""
    clock(cody, "2026-06-15", "23:59"); open_ = {k: b for k, b in worked(a, "referral").items() if b["hours_left"] is not None}; since = lambda f: {k: b for k, b in open_.items() if b["first_visit_due"]["counted_from"] == f}
    rid, b = min(since("the referral").items(), key=lambda x: x[1]["arrived"]["at"]); t = seen(cody.get(f"/referrals/{rid}/clock")); assert "Counted from The referral" in t and re.search(r"Elapsed \d+(h| days) of 48h", t), t
    def home(on):
        with eyes(a) as c: store.put(c, "referrals", rid, dict(home_on=on), rid[4:], why="The hospital called")
        return seen(cody.get(f"/referrals/{rid}/clock"))
    t = home("2026-06-14"); assert "Counted from The return home" in t and "Elapsed Since Jun 14, no hour given" in t and "Due Tomorrow" in t and "The last day that's on time." in t and "since the clock started" not in t
    t = home("2026-06-17"); assert "Elapsed Not started" in t and "The clock hasn't started." in t and "Going home from the hospital" in t and "Due Jun 19" in t
    rid = next(iter(since("the ordered start date"))); t = seen(cody.get(f"/referrals/{rid}/clock")); assert "Counted from The ordered start date" in t and re.search(r"Elapsed \S+( days| min)? since the referral", t) and "of 48h" not in t
    for k in open_:
        t = seen(cody.get(f"/referrals/{k}/clock"))
        if "Something is due sooner" in t: first = min(x["due"] for x in worked(a, "mismatch-referral", k[4:]).values() if x["state"] == "open" and x["due"]); assert first < open_[k]["first_visit_due"]["at"], k

def test_the_decision_page_keeps_a_referral_waiting_and_knows_no_payer(a, ruth):
    page = ruth.text(f"{R}/decision"); who = re.findall(r'<option value="(EMP-\d+)"', page); assert who
    ruth.post(f"{R}/waiting", why="Waiting on the medicine list.", owner=who[-1], by="2026-05-04T19:00")
    with db.connect(a, "owner") as c: b = store.get(c, "referrals", RID)
    assert (b["waiting_reason"], b["owner"], b["follow_up_at"][:16]) == ("Waiting on the medicine list.", who[-1], "2026-05-04T19:00")
    for bad in (dict(why=""), dict(owner="nobody"), dict(by="2026-05-04T09:00"), dict(by="soon")):
        ruth.post(f"{R}/waiting", **{**dict(why="Changed", owner=who[0], by="2026-05-05T09:00"), **bad})
        with db.connect(a, "owner") as c: assert store.get(c, "referrals", RID)["waiting_reason"] == "Waiting on the medicine list.", bad
    clock(ruth, "2026-06-15", "23:59")
    with db.connect(a, "owner") as c: payers = {r["body"]["name"] for r in store.find(c, "payers")}; some = [r["key"] for r in store.find(c, "referrals")][::8][:100]
    assert payers and len(some) == 100
    for rid in some:
        r = ruth.get(f"/referrals/{rid}/decision"); t = r.get_data(as_text=True); assert r.status_code == 200, rid
        assert "$" not in seen(r) and not re.search(r"medicare|medicaid|insurance|star rating|readmi", t, re.I) and not any(p in t for p in payers), rid

def test_every_board_opens_for_every_state_a_referral_can_be_in(a, cody):
    clock(cody, "2026-06-15", "23:59"); pick = {}
    for k, b in worked(a, "referral").items(): pick.setdefault((b["status"], b.get("hours_left") is None, b.get("hours_left") is not None and b["hours_left"] < 0), k)
    print(pick); assert len(pick) >= 3
    for state, rid in pick.items():
        for u in ("checks", "voices", "clock", "decision"):
            r = cody.get(f"/referrals/{rid}/{u}"); assert r.status_code == 200 and not re.search(r">None<|\bnan\b|Traceback", r.get_data(as_text=True)), (state, rid, u)

def test_who_may_open_the_boards_and_the_question(a, ruth, staff):
    nurse = staff("Intake nurse", "North"); assert nurse.get(f"{R}/checks").status_code == nurse.get(f"{R}/question/order").status_code == 200
    far = staff("Intake nurse", "South"); assert far.get(f"{R}/checks").status_code == far.get(f"{R}/question/order").status_code == far.post(f"{R}/question/order/send").status_code == 404
    aide = staff("Home health aide" if "Home health aide" in access.RULES else "RN"); assert aide.get(f"{R}/question/order").status_code in (403, 404) and aide.post(f"{R}/question/order/send").status_code in (403, 404)
    lead = staff("Director of nursing"); assert lead.get(f"{R}/checks").status_code == 200 and {lead.get(f"{R}/question/order").status_code, *(lead.post(f"{R}/question/order/{u}", words="x", request="y").status_code for u in ("check", "send", "answer"))} == {403}, "someone who can't open the question can't write one either"
    assert ruth.get("/referrals/RFL-MU-9999/checks").status_code == ruth.get(f"{R}/question/nothing").status_code == 404
    with db.connect(a, "owner") as c: assert c.execute("select count(*) n from log where what = 'Question to an office' and patient_id = %s", (PID,)).fetchone()["n"] >= 2
