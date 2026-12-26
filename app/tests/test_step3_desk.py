"""Step 3: the referral desk. A packet comes in, a person says yes or no, the first visit is made and the patient is registered
(HH-695, HH-698, HH-700, HH-701 and the front half of HH-727).
# parallel: 2"""
import html, io, os, re
import pytest
from faith import db, engine, intake, store

PRACTICE = os.path.join(os.path.dirname(__file__), "..", "..", "data", "practice-referral", "Stonebraker-referral-packet.pdf")
MARK = "MADE UP FOR TESTING. NOT A REAL PATIENT."

def pdf(pages):
    """A small PDF written by hand: each page is its lines of text."""
    esc = lambda s: s.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)"); objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Count %d /Kids [%s] >>" % (len(pages), " ".join(f"{4 + 2 * i} 0 R" for i in range(len(pages)))), "<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>"]
    for i, text in enumerate(pages):
        body = "BT /F1 10 Tf 40 760 Td 13 TL " + " ".join(f"({esc(l)}) Tj T*" for l in text.split("\n")) + " ET"
        objs += [f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * i} 0 R >>", f"<< /Length {len(body)} >>\nstream\n{body}\nendstream"]
    out, at = b"%PDF-1.4\n", []
    for n, o in enumerate(objs, 1): at.append(len(out)); out += f"{n} 0 obj\n{o}\nendobj\n".encode("latin-1")
    x = len(out); return out + (f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{a:010} 00000 n \n" for a in at) + f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF").encode()

# A packet from another office, in another person's style: labels with colons, last name first, days written out
OTHER = [f"""{MARK}
FAX COVER

TO: Marlow Home Health, intake
FROM: Silverthorn Clinic (made up)
DATE: June 2, 2026
RE: HOLLOWELL, Marguerite
DOB: July 9, 1941
SEX: F
ADDRESS: 18 Tin Cup Road, Sandy Ford, Marlow
TELEPHONE: 555-0188
INSURANCE: Heron Advantage
MEMBER ID: MADEUP90002
NEXT OF KIN: Dale Hollowell, son, 555-0189
PREFERRED LANGUAGE: English
START OF CARE: June 4, 2026""", f"""{MARK}
Physician Order for Home Health

Patient: Marguerite Hollowell    DOB: 07/09/1941
Reason for home health: Wound on the left lower leg
Skilled nursing 3 times a week for 4 weeks for wound care
Occupational therapy to evaluate and treat
Start of care date: 06/04/2026
Physician signature: Floyd Merriwold, MD    Date: 06/02/2026"""]

def text(r): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r if isinstance(r, str) else r.get_data(as_text=True))))
def said(r): from_ = [v for h, v in r.headers if h == "Set-Cookie" and "faith_said=" in v]; import urllib.parse as u; return u.unquote(from_[0].split("faith_said=")[1].split(";")[0]) if from_ else ""
def clock(p, day, time): p.post("/clock", day=day, time=time)
def drop(p, data, **f): return p.c.post("/operations/referrals/packet", data=dict(f, csrf=p.csrf, packet=(io.BytesIO(data), "Real Person Name.pdf")), content_type="multipart/form-data")
def practice(): return open(PRACTICE, "rb").read()
def one(a, source, key):
    """A record as the agency's clock has it."""
    with db.connect(a, "owner") as c: r = c.execute("select merged(body order by known_at, part_id) b from part where source = %s and record_key = %s and known_at <= (select now_at from agency_clock)", (source, key)).fetchone(); return r and r["b"]
def count(a, sql="select count(*) n from part", *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchone()["n"]
def slots(page): return re.findall(r'name="slot" value="([^"|]+\|[^"]+)"', page)

@pytest.fixture(scope="module", autouse=True)
def tidy(a):
    """Takes out what this file added, so the next file on this agency finds the 1,000 patients it expects."""
    with db.connect(a, "owner") as c: top = c.execute("select max(batch_id) b from batch").fetchone()["b"]; team = {(r["staff_id"], r["patient_id"]) for r in c.execute("select staff_id, patient_id from care_team")}
    yield
    with db.connect(a, "owner") as c:
        c.execute("delete from device_sent where visit in (select record_key from part where batch_id > %s and source = 'visits')", (top,)); c.execute("delete from part where batch_id > %s", (top,)); c.execute("update worked_state set version = 'none'")
        for r in c.execute("select staff_id, patient_id from care_team").fetchall():
            if (r["staff_id"], r["patient_id"]) not in team: c.execute("delete from care_team where staff_id = %s and patient_id = %s", (r["staff_id"], r["patient_id"]))
@pytest.fixture
def june(cody): clock(cody, "2026-06-02", "13:05"); return cody

# HH-727, the front half: from the packet to the first visit, with no hands on the database
def test_HH_727_the_patient_from_the_packet_is_on_the_nurses_phone_and_gets_charted(a, june, staff):
    """The half that step 4 adds: on the day, the visit is on that nurse's device with the brief, the note is signed there, and it's in the chart the office opens."""
    from conftest import Person
    from device import Device, GOOD
    from faith import adapt
    desk = staff("Intake nurse", "North"); rid = drop(desk, practice()).headers["Location"].split("/")[-1]; pid = rid.removeprefix("RFL-")
    if not (one(a, "referrals", rid) or {}).get("first_visit_id"): desk.post(f"/operations/referrals/{rid}/accept", slot=next(x for x in slots(desk.text(f"/operations/referrals/{rid}")) if not x.endswith("2026-06-02")))
    vid = one(a, "referrals", rid)["first_visit_id"]; v = one(a, "visits", vid)
    with db.connect(a, "owner") as c: login = c.execute("select login from person where person_id = %s", (v["staff_id"],)).fetchone()["login"]; other = c.execute("select login from person where role = 'RN' and person_id <> %s and branch = 'South' limit 1", (v["staff_id"],)).fetchone()["login"]
    clock(june, v["date"], "08:30"); d = Device(Person(a, login, a["staff_password"])); assert vid in d.v, (v, d.pack["now"], d.pack["me"], list(d.v)); assert d.v[vid]["may_open"] and d.v[vid]["patient"] == pid and pid in d.pack["charts"] and any(x["id"] == pid and x["name"] == "Virgil Stonebraker" for x in d.pack["patients"]) and vid not in Device(Person(a, other, a["staff_password"])).v
    assert d.v[vid]["scored"] and d.v[vid]["brief"]["why"]["words"]          # a first visit asks for the ten scores, and the brief says why home health
    d.add("arrive", vid, 0, identified=True); e = d.text(vid, *GOOD[d.v[vid]["discipline"]]); d.add("scores", vid, 20, items={k: 4 for k in d.v[vid]["scale"]["items"]}); u, n = d.note(vid, e, not_done={q["section"]: "Nothing to add today" for q in adapt.draft(e, {}, d.v[vid]["ask"])["questions"] if q["kind"] != "two"}); s = d.sign(vid, u, n); d.add("leave", vid, 60); d.sync(); got = d.last[s]; assert got["state"] == "kept", str((got, d.last[u]))
    clock(june, v["date"], "17:00"); done = one(a, "visits", vid); assert done["status"] == "done" and one(a, "documents", got["document"])["text"] and "Pain 2 of 10" in desk.text(f"/patients/{pid}/sources/{got['document']}") + one(a, "documents", got["document"])["text"]

def test_HH_727_a_dropped_packet_becomes_a_patient_with_a_first_visit(a, june, staff):
    desk = staff("Intake nurse", "North"); r = drop(desk, practice()); rid = r.headers["Location"].split("/")[-1]; pid = rid.removeprefix("RFL-")
    assert r.status_code == 302 and pid == f"MU-{count(a, '''select max(substring(record_key from 4)::int) n from part where source = 'patients' '''):04d}" and int(pid[3:]) > 1000
    p, ref = one(a, "patients", pid), one(a, "referrals", rid)
    assert {k: p[k] for k in ("first", "last", "birth_date", "sex", "phone", "branch", "payer_id", "member_number", "helper", "helper_name", "helper_phone", "lives")} == dict(first="Virgil", last="Stonebraker", birth_date="1950-03-14", sex="M", phone="555-0142", branch="North", payer_id="PAY-1", member_number="MADEUP90001", helper="Daughter", helper_name="June Stonebraker", helper_phone="555-0143", lives="alone") and p["address"].startswith("212 Quarry Lane, Pinfield")
    assert (ref["office_id"], ref["ordering_practitioner"], ref["following_practitioner"], ref["home_on"], ref["ordered_start"], sorted(ref["disciplines"]), ref["received_at"]) == ("REF-01", "DOC-001", None, "2026-06-02", None, ["PT", "SN"], "2026-06-02T13:05")
    assert p["language"] is None and p["texting"] is None          # the packet doesn't say, so FAITH doesn't either
    with db.connect(a, "owner") as c: docs = c.execute("select body from part where source = 'documents' and patient_id = %s order by record_key", (pid,)).fetchall()
    assert [(d["body"]["page_from"], d["body"]["page_to"]) for d in docs] == [(i, i) for i in range(1, 8)] and all("MADE UP" in d["body"]["text"] for d in docs)
    # It's in the queue, and the checks have run
    q = desk.text("/operations/referrals"); assert f'href="/operations/referrals/{rid}"' in q and "Virgil Stonebraker" in q
    page = desk.text(f"/operations/referrals/{rid}"); assert "Prepare decision" in page and page.count('class="checkline"') == 10 and "of 10 met" in page
    # Yes, with a clinician and a day from who's really open
    s = slots(page); assert s and all(x.split("|")[1] >= "2026-06-02" for x in s); nurse, on = s[0].split("|")
    assert said(desk.post(f"/operations/referrals/{rid}/accept", slot=s[0])) == "Accepted, and the first visit is made. Tell the office."
    ref = one(a, "referrals", rid); v = one(a, "visits", ref["first_visit_id"]); assert (ref["decision"], ref["decided_by"], v["staff_id"], v["date"], v["visit_type"], v["status"], v["patient_id"]) == ("Accepted", desk.row["person_id"], nurse, on, "SOC", "scheduled", pid)
    assert not ref.get("first_visit")          # that's written when it's done, not when it's planned
    # The clinician who's going can open the chart and the brief. Someone who isn't, can't
    with db.connect(a, "owner") as c: x = c.execute("select login from person where person_id = %s", (nurse,)).fetchone()["login"]; y = c.execute("select login from person where role = 'RN' and branch = 'South' order by person_id limit 1").fetchone()["login"]
    from conftest import Person
    rn, other = Person(a, x, a["staff_password"]), Person(a, y, a["staff_password"])
    assert f'href="/admissions/{rid}/assessment"' in rn.text(f"/patients/{pid}") and "Virgil Stonebraker" in rn.text(f"/admissions/{rid}/assessment"); assert other.get(f"/admissions/{rid}/assessment").status_code == 404
    # Registered, without typing again what the packet says
    e = f"/operations/enrollment/{rid}"; form = desk.text(e); assert 'value="Virgil"' in form and 'value="555-0142"' in form and "Not in the packet" in form and "looks like the same person" not in form
    assert "Still needed before this is finished: preferred language" in said(desk.post(e + "/finish")) and not one(a, "patients", pid).get("registered_at")
    desk.post(e, language="English", phone_kind="Mobile"); assert said(desk.post(e + "/finish")) == "Registration is finished."; p = one(a, "patients", pid); assert p["registered_by"] == desk.row["person_id"] and p["needs_interpreter"] is False and p["first"] == "Virgil"
    # The same PDF again is the same referral
    n = count(a); again = drop(desk, practice()); assert again.headers["Location"].endswith(rid) and "already here" in said(again) and count(a) == n

@pytest.mark.parametrize("name, data, why", [
    ("one page isn't marked", lambda: pdf([OTHER[0], OTHER[1].replace(MARK, "Page 2")]), "1 of 2 pages doesn't"), ("no page is marked", lambda: pdf([x.replace(MARK, "") for x in OTHER]), "none of them does"),
    ("a scan with no words", lambda: pdf([OTHER[0], ""]), "1 of 2 pages doesn't"), ("a picture", lambda: b"\x89PNG\r\n\x1a\n" + b"MADE UP" * 50, "isn't a PDF"), ("a Word file named .pdf", lambda: b"PK\x03\x04" + b"0" * 500, "isn't a PDF"), ("nothing", lambda: b"", "isn't a PDF"),
    ("a broken PDF", lambda: b"%PDF-1.4\nMADE UP this isn't really one", "couldn't open that PDF"), ("too big", lambda: pdf(OTHER) + b"0" * intake.BYTES, "too big"), ("too many pages", lambda: pdf([MARK] * (intake.PAGES + 1)), "takes up to")])
def test_HH_727_a_file_that_could_be_about_a_real_person_is_never_kept(a, june, staff, name, data, why):
    desk = staff("Intake nurse", "South"); n = count(a); top = count(a, "select max(log_id) n from log"); r = drop(desk, data()); assert r.status_code == 400 and why in text(r), text(r)[:900]
    assert count(a) == n
    with db.connect(a, "owner") as c: log = [str(dict(x)) for x in c.execute("select * from log where log_id > %s", (top,))]
    assert any("'refused'" in x and "held unread and deleted" in x for x in log); assert not re.search("Hollowell|HOLLOWELL|Marguerite|Tin Cup|Real Person Name|90002", " ".join(log) + text(r))
    if name == "too big": assert drop(desk, b"%PDF-" + b"0" * (41 * 1024 * 1024)).status_code == 400 and count(a) == n          # also past the size the web server itself stops at

def test_a_packet_in_another_style_reads_the_same_way(a, june, staff):
    r = drop(june, pdf(OTHER)); rid = r.headers["Location"].split("/")[-1]; pid = rid.removeprefix("RFL-"); p, ref = one(a, "patients", pid), one(a, "referrals", rid)
    assert {k: p[k] for k in ("first", "last", "birth_date", "sex", "phone", "branch", "payer_id", "member_number", "helper", "helper_name", "helper_phone", "language")} == dict(first="Marguerite", last="Hollowell", birth_date="1941-07-09", sex="F", phone="555-0188", branch="South", payer_id="PAY-2", member_number="MADEUP90002", helper="Son", helper_name="Dale Hollowell", helper_phone="555-0189", language="English")
    assert "18 Tin Cup Road, Sandy Ford" in p["address"] and ref["ordered_start"] == "2026-06-04" and sorted(ref["disciplines"]) == ["OT", "SN"] and "left lower leg" in ref["reason"]
    # South's desk has it, North's can't see it
    assert staff("Intake nurse", "South").get(f"/operations/referrals/{rid}").status_code == 200; assert staff("Intake nurse", "North").get(f"/operations/referrals/{rid}").status_code == 404
    # More pages for someone who's waiting go with the same referral, and nothing already there is lost
    n = count(a, "select count(*) n from part where source = 'documents' and patient_id = %s", pid); more = drop(june, pdf([OTHER[0], f"{MARK}\nWound note\n\nPatient: Marguerite Hollowell    DOB: 07/09/1941\nLeft lower leg wound 2 by 3 cm on June 2, 2026. Dressed with foam."])); assert more.headers["Location"].endswith(rid) and "New pages" in said(more)
    assert count(a, "select count(*) n from part where source = 'documents' and patient_id = %s", pid) == n + 2 and count(a, "select count(distinct record_key) n from part where source = 'referrals' and patient_id = %s", pid) == 1 and "More pages came in" in text(june.text(f"/operations/referrals/{rid}?doc=none"))

def test_a_packet_that_does_not_say_who_it_is_about_asks(a, june):
    no_name = pdf([re.sub(r"RE: .*|DOB: .*", "", OTHER[0]).replace("18 Tin Cup Road, Sandy Ford, Marlow", "").replace("Silverthorn Clinic (made up)", "the front desk")]); n = count(a)
    r = drop(june, no_name); assert r.status_code == 400 and "couldn't find the patient's name" in text(r) and count(a) == n
    r = drop(june, no_name, first="Odell", last="Fairwater"); assert "couldn't find a birth date" in text(r) and 'value="Fairwater"' in r.get_data(as_text=True) and count(a) == n
    r = drop(june, no_name, first="Odell", last="Fairwater", birth_date="1939-02-03"); assert "which branch covers this address" in text(r) and count(a) == n
    r = drop(june, no_name, first="Odell", last="Fairwater", birth_date="1939-02-03", branch="West"); p = one(a, "patients", r.headers["Location"].split("RFL-")[-1]); assert (p["last"], p["birth_date"], p["branch"]) == ("Fairwater", "1939-02-03", "West")

def test_the_words_for_names_and_days():
    assert [intake.person(x) for x in ("Virgil Stonebraker, born 03/14/1950, age 76, male", "STONEBRAKER, Virgil", "Mrs. Ruth Ann Ellings (made up)", "Dale", "")] == [("Virgil", "Stonebraker"), ("Virgil", "Stonebraker"), ("Ruth Ann", "Ellings"), ("", ""), ("", "")]
    assert intake.days_in("03/14/1950, 2026-02-30, June 2, 2026 and 13/13/2020, Sept 9 1941") == ["1950-03-14", "2026-06-02", "1941-09-09"]
    form, line = "Phone    555-0100\nInsurance        Heron Advantage, number MADEUP1", "Patient Selma Dunmarsh, born 1946-04-25. 6146 Magnolia Cut, Pinfield, Marlow (made up). Phone 555-0159."
    assert (intake.said(form, "phone"), intake.said(line, "phone"), intake.said(form, "plan"), intake.said(line, "helper")) == ("555-0100", "555-0159", "Heron Advantage, number MADEUP1", "")

# HH-695
def test_HH_695_what_intake_learned_is_in_the_brief_and_not_asked_again(a, cody):
    seen = 0; FACTS = ("address", "phone", "helper", "language", "lives", "home_hazards", "allergies", "advance_directive")
    for on, time in (("2026-02-25", "16:00"), ("2026-05-04", "12:00"), ("2026-06-02", "13:05")):
        clock(cody, on, time); cody.get("/operations/referrals"); engine.ensure(a)
        with db.connect(a, "owner") as c: rows = c.execute("select r.record_key k, r.patient_id p, r.body from worked_out r where source = 'first-brief' and exists (select 1 from worked_out w where w.source = 'referral' and w.record_key = r.record_key and w.body->'hours_left' <> 'null'::jsonb) order by r.record_key").fetchall()
        for r in rows[:9]:
            page = cody.text(f"/admissions/{r['k']}/assessment"); t = text(page).lower(); p = one(a, "patients", r["p"]); seen += 1
            for f in FACTS: assert str(p.get(f) or "").replace("None", "").lower() in t, (r["k"], f, p.get(f))
            for f in r["body"]["facts_known"]: assert " ".join(str(f["value"]).lower().split()) in t, (r["k"], f)
            asks = " ".join(re.findall(r"The packet doesn't say [^.]+", text(page))); assert not (p["language"] and "language" in asks) and not (p.get("home_hazards") and "hazards" in asks) and not (p["helper"] and "who helps" in asks), (r["k"], asks)
    assert seen >= 20, seen

# HH-698
def test_HH_698_each_kind_of_gap_goes_its_own_way_and_none_holds_the_visit(a, june, staff):
    """One gap of each kind: two medicine lists that disagree, an order nobody signed, and nobody named at home."""
    lists = lambda dose: f"Warfarin {dose} mg once a day\nLisinopril 10 mg once a day"
    packet = [f"{MARK}\nReferral cover sheet\n\nPatient: Orson Tillwater    DOB: 04/02/1944\nAddress: 9 Lantern Hill, Cold Fork, Marlow\nPhone: 555-0171\nFrom: Hathermoor Hospital (made up)\nInsurance: Traditional Medicare\nDate: 06/02/2026",
        f"{MARK}\nHome health order\n\nPatient: Orson Tillwater    DOB: 04/02/1944\nReason for home health: Heart failure\nSkilled nursing to evaluate and treat, teach the new medicines\nDate: 06/02/2026\nPhysician signature: pending",
        f"{MARK}\nHospital medicine list\nDate: 06/02/2026\n\n{lists(5)}", f"{MARK}\nMedicine list from the office, printed 05/11/2026\n\n{lists(2)}"]
    r = drop(june, pdf(packet)); rid = r.headers["Location"].split("/")[-1]; pid = rid.removeprefix("RFL-"); engine.ensure(a)
    with db.connect(a, "owner") as c: checks = {k["key"].removeprefix(rid + "-"): k["body"] for k in store.worked(c, "referral-check", pid)}; ref = store.worked(c, "referral", pid)[0]["body"]
    assert (checks["medicines"]["result"], checks["medicines"]["goes_to"], checks["medicines"]["urgent"]) == ("not met", "Nurse", True); assert (checks["order"]["result"], checks["order"]["goes_to"], checks["order"]["urgent"]) == ("not met", "Office", False)
    desk = staff("Intake nurse", "North"); page = desk.text(f"/operations/referrals/{rid}"); lines = {m[1]: text(m[0]) for m in re.finditer(r'<a[^>]*check=([\w-]+)#page[^>]*>.*?</a>', page, re.S)}
    assert "A nurse, now" in lines["medicines"] and "Holds the claim, not the visit" in lines["order"]
    brief = text(desk.text(f"/admissions/{rid}/assessment")); assert "The packet doesn't say who helps at home" in brief and "Medicines the two lists disagree on" in brief
    # Yes anyway, and the visit is inside the 48 hours
    s = next(x for x in slots(page)); assert "the first visit is made" in said(desk.post(f"/operations/referrals/{rid}/accept", slot=s)); v = one(a, "visits", f"{pid}-V01"); assert v["date"] <= ref["first_visit_due"]["at"][:10] == "2026-06-04"

# HH-700
def test_HH_700_the_accept_screen_never_shows_the_money_or_a_partners_record(a, cody, staff):
    with db.connect(a, "owner") as c: plans = [intake.plain(r["n"]) for r in c.execute("select body->>'name' n from part where source = 'payers'")]
    BAD = re.compile("|".join(map(re.escape, plans)) + r"|medicare|medicaid|commercial|madeup\d|\$\s*\d|\bpays?\b|payment|reimburs|\brevenue\b|\bmargin\b|\bprofit|per visit|per period|readmi|win rate|conversion|\d+(?:\.\d+)?\s*(?:%|percent) of (?:their|this office)|before the first visit is approved", re.I); shown, waiting = 0, 0
    for on, time in (("2026-04-14", "15:00"), ("2026-06-02", "13:05")):
        clock(cody, on, time); cody.get("/operations/referrals")
        with db.connect(a, "owner") as c: rows = [(r["k"], r["branch"]) for r in c.execute("select record_key k, branch from worked_out where source = 'referral' order by body->>'status' <> 'waiting', body->>'status' <> 'accepted', body->'arrived'->>'at' desc limit 50")]; open_ = c.execute("select count(*) n from worked_out where source = 'referral' and body->>'status' = 'waiting'").fetchone()["n"]
        waiting += min(open_, 50); desk = {b: staff("Intake nurse", b) for b in ("North", "South", "East", "West")}
        for i, (rid, branch) in enumerate(rows):
            for u in (f"/operations/referrals/{rid}", f"/operations/referrals/{rid}?check=payer") if i < 25 else (f"/operations/referrals/{rid}",):
                page = cody.text(u); assert (m := BAD.search(re.sub(r'name="csrf" value="[^"]+"', "", page))) is None, (rid, u, page[max(0, m.start() - 160):m.end() + 60]); assert "Intake decision" in page
            mine = desk[branch].text(f"/operations/referrals/{rid}"); assert "Intake decision" in mine and not BAD.search(re.sub(r'name="csrf" value="[^"]+"', "", mine)); shown += 1
    assert shown == 100 and waiting >= 5; print(f"{shown} screens, {waiting} of them waiting for a yes or no")
    t = text(cody.text(f"/operations/referrals/{rows[0][0]}")); assert all(x in t for x in ("What's needed", "Caseload", "Staffing", "Skills"))

# HH-701
def test_HH_701_every_decline_has_a_reason_and_a_dated_word_to_the_office(a, cody):
    with db.connect(a, "owner") as c: rows = c.execute("select r.record_key k, r.patient_id p, merged(r.body order by r.known_at, r.part_id) b from part r where r.source = 'referrals' and r.patient_id <= 'MU-1000' group by 1, 2").fetchall()
    no = [r for r in rows if r["b"].get("decision") == "Declined"]; assert len(no) == 34
    clock(cody, "2026-07-05", "10:00"); cody.get("/operations/referrals")
    for r in no:
        t = text(cody.text(f"/operations/referrals/{r['k']}")); assert r["b"]["decline_reason"].rstrip(".") in t and re.search(r"Office told Letter dated [A-Z][a-z]{2} \d+", t) and "We called the office" in t, r["k"]
    assert "Tell the office" not in text(cody.text("/operations/referrals"))

def test_HH_701_a_no_is_not_finished_until_the_office_hears(a, june, staff):
    june.get("/operations/referrals")
    with db.connect(a, "owner") as c: r = c.execute("select record_key k, patient_id p, branch from worked_out where source = 'referral' and body->>'status' = 'waiting' and patient_id <= 'MU-1000' order by record_key limit 1").fetchone()
    desk = staff("Intake nurse", r["branch"]); u = f"/operations/referrals/{r['k']}"
    for bad in (dict(), dict(reason="Because"), dict(reason="Something else", more=" ")): assert "Write down the reason" in said(desk.post(u + "/decline", **bad)) and not one(a, "referrals", r["k"]).get("office_told_at") and "decline_words" not in one(a, "referrals", r["k"])
    assert "still has to hear it today" in said(desk.post(u + "/decline", reason="Nobody here has the skill it takes"))
    t = text(desk.text(u)); assert "This no isn't finished" in t and "Nobody here has the skill it takes" in t and "Do it today" in t; q = desk.text("/operations/referrals"); row = next(x for x in q.split("<tr")[1:] if r["k"] in x); assert "Tell the office" in row
    assert "Say how the office was told" in said(desk.post(u + "/told", how="Pigeon", who="Pat")); assert "Written down" in said(desk.post(u + "/told", how="Phone", who="Pat Weller"))
    b = one(a, "referrals", r["k"]); assert (b["decision"], b["decided_by"], b["office_told_by"], b["office_told_at"]) == ("Declined", desk.row["person_id"], desk.row["person_id"], "2026-06-02T13:05"); assert "This no isn't finished" not in text(desk.text(u)) and r["k"] not in desk.text("/operations/referrals")
    assert "already decided" in said(desk.post(u + "/decline", reason="The patient said no"))

# Who may, and what can't be slipped past the page
def test_the_desk_is_only_for_the_people_who_work_it(a, june, staff):
    june.get("/operations/referrals")
    with db.connect(a, "owner") as c: r = c.execute("select record_key k, branch from worked_out where source = 'referral' and body->>'status' = 'waiting' and patient_id <= 'MU-1000' order by record_key desc limit 1").fetchone()
    u = f"/operations/referrals/{r['k']}"; n = count(a)
    for role in ("RN", "Scheduler", "Biller", "AIDE", "Orders clerk", "Business development"):
        p = staff(role)
        for x in ("/operations/referrals", u, f"/operations/enrollment/{r['k']}"): assert p.get(x).status_code == 403, (role, x)
        for x in ("/accept", "/decline", "/told", "/progress", "/visit"): assert p.post(u + x, reason="The patient said no", slot="").status_code == 403, (role, x)
        assert drop(p, practice()).status_code == 403
    away = staff("Intake nurse", next(b for b in ("North", "South") if b != r["branch"])); assert away.post(u + "/accept", slot="").status_code == 404 and count(a, "select count(*) n from part where source in ('referrals','visits','patients')") and count(a) == n
    assert june.c.post(u + "/accept", data=dict(slot="")).status_code in (400, 403) and count(a) == n          # no token, no change

def test_a_clinician_who_is_not_open_is_never_sent(a, june, staff):
    june.get("/operations/referrals")
    with db.connect(a, "owner") as c:
        r = c.execute("select record_key k, patient_id p, branch from worked_out where source = 'referral' and body->>'status' = 'waiting' and patient_id <= 'MU-1000' order by record_key desc limit 1").fetchone(); off = c.execute("select t.body b, s.branch from part t join part s on s.source = 'staff' and s.record_key = t.body->>'staff_id' where t.source = 'time-off' and s.body->>'role' = 'RN' and t.body->>'to' > '2026-06-02' and t.known_at < '2026-06-02' limit 1").fetchone()
        far = c.execute("select person_id from person where role = 'RN' and branch <> %s limit 1", (r["branch"],)).fetchone()["person_id"]
    u = f"/operations/referrals/{r['k']}"; n = count(a)
    for bad, why in ((f"{far}|2026-06-03", "isn't open that day"), ("EMP-9999|2026-06-03", "isn't open that day"), (f"{far}|2026-06-01", "has passed"), (f"{far}|soon", "Choose who goes first")): assert why in said(june.post(u + "/accept", slot=bad)) and count(a) == n and not one(a, "referrals", r["k"]).get("decision") == "Accepted" or one(a, "referrals", r["k"]).get("decided_by") != "CODY"
    if off:
        class K: s = a
        days = [intake.day(max(off["b"]["from"], "2026-06-02"))]; assert off["b"]["staff_id"] not in {o["staff_id"] for o in intake.openings(K, "CODY", off["branch"], ["SN"], days)}
    # Yes with nobody to send yet, then the visit
    assert "Nobody is going yet" in said(june.post(u + "/accept", slot="")); page = june.text(u); assert "Make the first visit" in page and "Nobody is going yet" in text(page)
    s = slots(page)[0]; assert "on the schedule" in said(june.post(u + "/visit", slot=s)) and "already on the schedule" in said(june.post(u + "/visit", slot=s)) and "already accepted" in said(june.post(u + "/accept", slot=s))

def test_progress_is_kept_and_passed_on(a, june, staff):
    rid = drop(june, pdf([OTHER[0].replace("HOLLOWELL, Marguerite", "BRIDEWELL, Hester").replace("July 9, 1941", "May 5, 1938"), OTHER[1].replace("Marguerite Hollowell", "Hester Bridewell").replace("07/09/1941", "05/05/1938"), MARK])).headers["Location"].split("/")[-1]; u = f"/operations/referrals/{rid}"; desk = staff("Intake nurse", "South")
    assert "1 page FAITH couldn't read or name Read page 3 yourself" in text(desk.text(u))          # a page with nothing on it is named, never skipped
    assert "has passed" in said(desk.post(u + "/progress", on="2026-06-01", at="09:00")); assert said(desk.post(u + "/progress", owner=desk.row["person_id"], on="2026-06-03", at="09:00", why="The nurse is checking the wound order", contact="yes")) == "Saved." and said(desk.post(u + "/progress", owner=desk.row["person_id"])) == "Nothing had changed."
    b = one(a, "referrals", rid); assert (b["owner"], b["follow_up_at"], b["contact_verified_by"], b.get("decision")) == (desk.row["person_id"], "2026-06-03T09:00", desk.row["person_id"], None); page = desk.text(u); assert "The nurse is checking the wound order" in page and f"By {desk.row['name']}" in page
    # What a helper may hear is the patient's to say, and the plan's answer is written down by the person who asked
    e = f"/operations/enrollment/{rid}"; assert "Only the patient can say" in said(desk.post(e + "/helper", name="Dale Hollowell", tie="Son", scope="Visit times only")); desk.post(e + "/helper", name="Dale Hollowell", tie="Son", scope="Visit times only", asked="yes"); c_ = one(a, "contact", f"contact-{rid[4:]}-helper"); assert c_["may_hear_about"] == "Visit times only" and c_["confirmed_at"] == "2026-06-02T13:05"
    assert "Answer all three" in said(desk.post(e + "/coverage", active="yes")); desk.post(e + "/coverage", active="yes", other="no", hospice="no"); assert "Active, checked Jun 2" in text(desk.text(e)) and "The plan is active Yes" in text(desk.text(u + "?check=payer"))

def test_the_clinician_decides_admission_and_intake_closes_it(a, june, staff):
    rid = drop(june, pdf([OTHER[0].replace("HOLLOWELL, Marguerite", "PENROSE, Alma").replace("July 9, 1941", "March 3, 1940"), OTHER[1].replace("Marguerite Hollowell", "Alma Penrose").replace("07/09/1941", "03/03/1940").replace("06/04/2026", "06/02/2026")])).headers["Location"].split("/")[-1]; pid = rid[4:]; u, w = f"/operations/referrals/{rid}", f"/admissions/{rid}"
    s = next(x for x in slots(june.text(u)) if x.endswith("2026-06-03")); june.post(u + "/accept", slot=s)
    with db.connect(a, "owner") as c: login = c.execute("select login from person where person_id = %s", (s.split("|")[0],)).fetchone()["login"]
    from conftest import Person
    rn = Person(a, login, a["staff_password"]); assert "opens on the day of the first visit" in said(rn.post(w + "/findings", priority="Walk to the mailbox")) and "Nobody can write here yet" in rn.text(w + "/assessment")
    clock(june, "2026-06-03", "10:00"); page = rn.text(w + "/assessment"); assert "Dale Hollowell, Son, 555-0189" in text(page) or "Dale Hollowell, Son, 555-0189" in html.unescape(page)
    assert "Save what you found first" in said(rn.post(w + "/decision", admit="yes")); assert "2 things written" in said(rn.post(w + "/findings", priority="Walk to the mailbox", mobility="Drives himself to work every day", help="Dale Hollowell, Son, 555-0189"))          # the help is what intake already had, so it isn't a finding
    f = one(a, "fact", f"fact-{rid}-mobility"); assert f["says"] == "Drives himself to work every day" and f["author"] == s.split("|")[0] and f["written_at"] == "2026-06-03T10:00"
    assert "Write down why" in said(rn.post(w + "/decision", admit="no")); assert "Intake closes" in said(rn.post(w + "/decision", admit="no", why="Leaves home every day without trouble")); assert rn.post(u + "/not-admitted").status_code == 403
    desk = staff("Intake nurse", "South"); t = text(desk.text(u)); assert "The clinician didn't admit" in t and "mailbox" not in t; assert "Closed" in said(desk.post(u + "/not-admitted")); b = one(a, "referrals", rid); assert (b["decision"], b["decline_reason"]) == ("Accepted, not admitted", "Leaves home every day without trouble") and one(a, "patients", pid)["status"] == "Not admitted after the first visit"

# What the second look found
def sheet(first, last, dob="04/02/1944", extra=(), plan="Traditional Medicare"):
    return pdf([f"{MARK}\nReferral cover sheet\n\nPatient: {first} {last}    DOB: {dob}\nAddress: 9 Lantern Hill, Cold Fork, Marlow\nPhone: 555-0171\nFrom: Hathermoor Hospital (made up)\nInsurance: {plan}\nDate: 06/02/2026",
        f"{MARK}\nHome health order\n\nPatient: {first} {last}    DOB: {dob}\nReason for home health: Heart failure\nSkilled nursing 2 times a week for 4 weeks, teach the new medicines\nDate: 06/02/2026\nPhysician signature: Floyd Merriwold, MD   06/02/2026", *extra])
def new(p, *a, **k): return drop(p, sheet(*a, **k)).headers["Location"].split("/")[-1]

def test_HH_700_an_insurance_page_or_a_plan_nobody_knows_stays_off_the_accept_screen(a, june, staff):
    plan = f"{MARK}\nInsurance page\n\nPatient: Cora Vellumbrook    DOB: 05/06/1941\nPrimary insurance\nHumana Gold Plus HMO\nMember ID: 777-555\nGroup number: 88123\nCopay $35 per visit, plan pays 80%\nAllowed amount per visit    $142.50\nPrior authorization number AU-5521"
    note = f"{MARK}\nVisit note\nPatient: Cora Vellumbrook  DOB: 05/06/1941\nSeen in person 06/01/2026 for heart failure.\nShe has Sunrise Health Choice PPO and a $35 copay. Needs a walker to leave the house.\nPlan of care: teach a low salt diet."
    rid = new(june, "Cora", "Vellumbrook", "05/06/1941", [plan, plan.replace("Insurance page", "Insurance information"), note], "Sunrise Health Choice PPO"); desk = staff("Intake nurse", "North"); u = f"/operations/referrals/{rid}"; page = desk.text(u)
    for x in {u, *(html.unescape(h) for h in re.findall(r'href="([^"]+)"', page) if html.unescape(h).startswith(u + "?"))}:
        t = html.unescape(desk.text(x))
        for bad in ("Humana", "Gold Plus", "Sunrise", "PPO", "HMO", "777-555", "88123", "$35", "142.50", "80%", "AU-5521"): assert bad not in t, (x, bad)
    t = text(page); assert "Needs a walker to leave the house" in t and "Plan of care: teach a low salt diet" in t and "Read it on the registration page" in t          # only the plan goes
    for x in ("checks", "voices", "clock", "decision"):          # the ten checks and the four voices name the plan, which is one of the checks, and never an amount
        t = html.unescape(desk.text(f"/referrals/{rid}/{x}")); t = re.sub(r"<script.*?</script>", "", t, flags=re.S); assert "Vellumbrook" in t, x; assert not re.search(r"\$\s?\d|142\.50|80%", t), (x, re.search(r".{90}(?:\$\s?\d|142\.50|80%).{30}", t))
        for y in sorted({html.unescape(h) for h in re.findall(r'href="([^"]+)"', t) if html.unescape(h).startswith("/referrals/") and "open=" in h}): z = desk.text(y); assert "$35" not in z and "142.50" not in z and "80%" not in z, y
    e = html.unescape(desk.text(f"/operations/enrollment/{rid}")); assert "Humana Gold Plus HMO" in e and "142.50" in e          # and the people who register it can still read it

def test_someone_whose_license_ran_out_is_never_offered_or_sent(a, june, staff):
    class K: s = a
    days = [intake.day("2026-06-02")]; off = [(b, o) for b in ("North", "South", "East", "West") for o in intake.openings(K, "CODY", b, ["SN"], days) if o["license"]]; assert off
    with db.connect(a, "owner") as c:
        for b, o in off: x = [r["body"] for r in store.find(c, "credentials") if r["body"]["staff_id"] == o["staff_id"] and r["body"]["credential"] == "Registered nurse license"]; assert not x or max(y["expires"] for y in x) < "2026-06-02" or "clear" in o["license"], o
    branch, o = next((b, o) for b, o in off if b == "North"); rid = new(june, "Orla", "Thistlewood"); u = f"/operations/referrals/{rid}"; page = june.text(u); slot = f"{o['staff_id']}|2026-06-02"
    assert slot not in slots(page) and f"Not offered: {o['name']}, {o['license']}" in text(page); n = count(a); assert "can't be sent" in said(june.post(u + "/accept", slot=slot)) and count(a) == n and not one(a, "referrals", rid).get("decision")

def test_a_form_nobody_could_save_comes_back_with_what_was_typed(a, june):
    """The server says the form was refused; ui.js keeps the boxes. The page part is checked in a browser."""
    rid = new(june, "Edmund", "Quillfeather"); u = f"/operations/referrals/{rid}"; flag = lambda r: any(h == "Set-Cookie" and "faith_again=1" in v for h, v in r.headers)
    assert flag(june.post(u + "/decline", reason="The patient said no", how="Phone")) and flag(june.post(u + "/progress", at="09:00")) and flag(june.post(f"/operations/enrollment/{rid}/helper", name="Dale")) and not flag(june.post(u + "/progress", why="Waiting on the note"))

def test_a_yes_and_a_no_at_once_leave_one_answer(a, june):
    from concurrent.futures import ThreadPoolExecutor
    rid = new(june, "Hazel", "Winterbourne"); u = f"/operations/referrals/{rid}"
    with ThreadPoolExecutor(2) as pool: r = [x.result() for x in (pool.submit(june.post, u + "/decline", reason="The patient said no"), pool.submit(june.post, u + "/accept", slot=""))]
    lost = [x for x in map(said, r) if "already" in x]; assert len(lost) == 1, [said(x) for x in r]
    b = one(a, "referrals", rid); assert b["decision"] in ("Accepted", "Declined") and bool(b.get("decline_reason")) == (b["decision"] == "Declined"); assert "already" in said(june.post(u + "/accept", slot="")) and one(a, "referrals", rid)["decision"] == b["decision"]
    assert "already decided" in said(june.post(u + "/progress", why="Too late"))

def test_the_office_hears_a_no_that_comes_after_a_yes(a, june):
    rid = new(june, "Basil", "Farthingale"); u, w = f"/operations/referrals/{rid}", f"/admissions/{rid}"; s = next(x for x in slots(june.text(u)) if x.endswith("2026-06-02")); june.post(u + "/accept", slot=s)
    assert "The office knows" in said(june.post(u + "/told", how="Phone", who="Harriet")) and "Somebody already wrote down" in said(june.post(u + "/told", how="Fax", who="Someone else")) and one(a, "referrals", rid)["office_told_who"] == "Harriet"
    with db.connect(a, "owner") as c: login = c.execute("select login from person where person_id = %s", (s.split("|")[0],)).fetchone()["login"]
    from conftest import Person
    rn = Person(a, login, a["staff_password"]); rn.post(w + "/findings", mobility="Walks to the store every day"); rn.post(w + "/decision", admit="no", why="Not homebound")
    assert "can't be taken back to blank" in said(rn.post(w + "/findings", mobility="")) and one(a, "fact", f"fact-{rid}-mobility")["says"] == "Walks to the store every day"
    assert "still has to hear it" in said(june.post(u + "/not-admitted")); t = text(june.text(u)); assert "This no isn't finished" in t and "didn't admit" in t; row = next(x for x in june.text("/operations/referrals").split("<tr")[1:] if rid in x); assert "Tell the office" in row
    assert "The office knows" in said(june.post(u + "/told", how="Phone", who="Harriet")); b = one(a, "referrals", rid); assert b["office_told_at"] == "2026-06-02T13:05" and rid not in june.text("/operations/referrals") and "This no isn't finished" not in text(june.text(u))

def test_who_has_it_can_be_changed_and_cleared(a, june, staff):
    rid = new(june, "Ione", "Marchbanks"); u = f"/operations/referrals/{rid}"; nurse, biller = staff("Intake nurse", "North").row["person_id"], staff("Biller").row["person_id"]
    assert "Choose someone at this branch" in said(june.post(u + "/progress", owner=biller)) and "Choose the day" in said(june.post(u + "/progress", on="", at="09:00")); assert not one(a, "referrals", rid).get("owner")
    june.post(u + "/progress", owner=nurse, on="2026-06-03", at="09:00", why="Waiting"); b = one(a, "referrals", rid); assert (b["owner"], b["follow_up_at"]) == (nurse, "2026-06-03T09:00")
    june.post(u + "/progress", owner="", on="", at="", why=""); b = one(a, "referrals", rid); assert not any(b.get(x) for x in ("owner", "follow_up_at", "waiting_reason"))

def test_the_packet_says_who_it_is_about_not_what_was_typed(a, june):
    n = count(a)
    for typed in (dict(first="Harold", last="Wrongman"), dict(birth_date="1950-01-01")): t = text(drop(june, sheet("Winifred", "Ashdown"), **typed)); assert "isn't what the packet says" in t and count(a, "select count(*) n from part where source in ('patients', 'referrals', 'documents') and patient_id > 'MU-1000' and body->>'last' = 'Wrongman'") == 0
    assert count(a, "select count(*) n from part where source = 'referrals' and body->>'referral_date' = '2026-06-02' and patient_id in (select patient_id from part where source = 'patients' and body->>'last' = 'Ashdown')") == 0
    r = drop(june, sheet("Winifred", "Ashdown"), first="Winifred", last="Ashdown", birth_date="1944-04-02"); pid = r.headers["Location"].split("-", 1)[1]; assert one(a, "patients", pid)["last"] == "Ashdown"
    # A second packet adds pages of its own and never writes over the first one's
    r = drop(june, sheet("Winifred", "Ashdown", extra=[f"{MARK}\nVisit note\nPatient: Winifred Ashdown\nSeen in person 06/01/2026"])); assert "New pages" in said(r) and r.headers["Location"].endswith(pid)
    with db.connect(a, "owner") as c: keys = [x["k"] for x in c.execute("select distinct record_key k from part where source = 'documents' and patient_id = %s order by 1", (pid,))]
    assert len(keys) == 5 and sum("-F2D" in k for k in keys) == 3
    g = june.get("/operations/referrals/packet"); assert g.status_code == 302 and g.headers["Location"].endswith("/operations/referrals")

def test_registration_takes_only_answers_that_fit_and_cuts_nothing(a, june):
    rid = new(june, "Leopold", "Gantry"); pid = rid[4:]; e = f"/operations/enrollment/{rid}"; save = lambda **f: said(june.post(e, **f)); was = one(a, "patients", pid)
    for bad in (dict(language="Klingon"), dict(payer_id="PAY-99"), dict(phone_kind="Pigeon"), dict(advance_directive="Perhaps"), dict(texting="Maybe")): assert "Choose one from the list" in save(**bad)
    assert "too long" in save(home_hazards="x" * 700) and one(a, "patients", pid) == was
    long_ = "Two dogs, a step with no rail, and the key is with the neighbor. " * 6; assert "1 thing changed" in save(home_hazards=long_) and one(a, "patients", pid)["home_hazards"] == long_.strip()
    assert "1 thing changed" in save(texting="No") and one(a, "patients", pid)["texting"] == "No"; n = count(a); assert june.post(e, home_hazards="a\0b").status_code == 400 and count(a) == n
