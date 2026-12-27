"""The outside exam (HH-714): a writer who isn't a programmer can fill in a case, FAITH never sees an answer, and nothing counts until a person says so."""
import csv, io, json, os, re, threading
import pytest
from exam import cases, exam
from test_step11_adding import said

HERE = os.path.dirname(os.path.dirname(os.path.abspath(exam.__file__))); PRACTICE = open(os.path.join(HERE, "exam", "practice-cases.csv"), "rb").read()
def rows(): return list(csv.DictReader(io.StringIO(PRACTICE.decode())))
def made(l): h = io.StringIO(); w = csv.DictWriter(h, cases.COLUMNS); w.writeheader(); w.writerows(l); return h.getvalue().encode()
def one(**f): return dict(rows()[0], **f)
def many(n, wrong=0, first=1):
    """n different cases, the last few with a problem in them. Each is its own patient, because one patient a hundred times isn't a hundred cases."""
    base, bad = rows()[0], rows()[1]; return [dict(b := bad if i > n - wrong else base, case_id=f"EXAM-{first + i - 1}", patient_story=f"Patient {first + i - 1}. " + b["patient_story"]) for i in range(1, n + 1)]
def why(**f): fine, bad, _ = exam.check(made([one(**f)])); assert not fine; return bad[0][1]

@pytest.fixture
def room(tmp_path, monkeypatch): monkeypatch.setattr(exam, "home", lambda: str(tmp_path / "exam")); monkeypatch.setattr(exam, "RESULTS", str(tmp_path / "results.csv")); return tmp_path

def test_the_form_is_the_one_outside_writers_were_given():
    with open(os.path.join(cases.AGENCY, "exam", "case-form.csv"), encoding="utf-8") as h: assert next(csv.reader(h)) == cases.COLUMNS
    assert cases.PAGES and all(r["case_id"].startswith("PRACTICE-") for r in rows())          # the builders' own cases can never pass for outside ones

@pytest.mark.parametrize("change, says", [(dict(case_id="7"), "EXAM- and a number"), (dict(written_by_license="Nurse Betty"), "no name"), (dict(records="She fell on Tuesday"), "has to begin with a date"), (dict(patient_story="A woman home after surgery. Medicare."), "how old"),
    (dict(patient_story="She's 80 and lives alone."), "who pays"), (dict(patient_story="She's 80. Medicare and Medicaid."), "Say which one is second"), (dict(as_of="soon"), "isn't a day"), (dict(as_of="2026-06-03"), "Only a planned visit can be later"), (dict(is_something_wrong="maybe"), "yes or no"), (dict(is_something_wrong="Yes"), "doesn't say what"), (dict(records=""), "missing records"),
    (dict(records="2026-06-02 | Visit, first visit | Seen"), "who made the visit"), (dict(records="2026-06-02 | Visit, RN, first visit | Function scores: eating 5, sit to stand 3"), "leave out oral hygiene"), (dict(records="2026-06-02 | Claim | It went"), "first and last day"), (dict(records="2026-06-02 | Approval | Yes"), "how many visits"),
    (dict(records="02.06.2026 | Visit, RN | Seen"), "Write the day like"), (dict(records="2026-06-02 | Visit, RN | Seen\n06.09.2026 Visit RN seen again"), "a day FAITH can't read"), (dict(records="2026-06-02 | Visit, RN - Seen"), "a second bar"), (dict(records="2026-06-02 | Visit, RN | Seen\n2026-06-09 Visit, RN, seen again"), "has no bar after it"),
    (dict(records="2026-06-02 | Visit, RN | Seen\nTuesday | Visit, RN | Seen"), "has a bar in it"), (dict(records="2026-06-02 25:00 | Visit, RN | Seen"), "isn't a time"), (dict(records="2026-06-31 | Visit, RN | Seen"), "isn't a day"), (dict(records="9999-12-15 | Discharge from care | Home"), "too far off"), (dict(records="2026-06-02 | Vist, RN | Seen"), "isn't one of the kinds"),
    (dict(records="2026-06-02 | Office visit | Seen"), "write it like \u201cPage, Office visit"), (dict(records="2026-06-02 | Visit, PT and OT | Seen"), "more than one job"), (dict(records="2026-06-02 | Order | Nursing 1 a week for 2 weeks. Signed by Dr. Eversole"), "whether the doctor signed it, and on what day"), (dict(records="2026-06-02 | Hospital stay | 2026-06-04 to 2026-06-01"), "before it begins"), (dict(records="2026-06-02 | Visit, RN | " + "a" * 60_001), "longer than"),
    (dict(records=rows()[0]["records"].replace("2026-06-01 11:00 | Referral", "2006-06-01 11:00 | Referral")), "One of the years looks wrong"), (dict(as_of="2062-06-10"), "One of the years looks wrong"), (dict(visit_type_or_stage="Referal"), "isn't a stage"), (dict(visit_type_or_stage="Intake"), "isn't a stage"), (dict(is_something_wrong="No", what_is_wrong="The visit was late"), "only be one of them"), (dict(is_something_wrong="", who_can_settle_it="Intake"), "part of an answer")])
def test_a_line_that_cant_be_read_says_what_to_fix(change, says): assert says in why(**change)

def test_one_bad_case_keeps_every_case_out(room):
    fine, bad, _ = exam.take("july", made([one(), one(case_id="PRACTICE-9", as_of="soon")])); assert len(fine) == 1 and [b[0] for b in bad] == ["PRACTICE-9"] and exam.got("july", "questions") is None
    assert [b[1] for b in exam.check(made([one(), one()]))[1]] == ["Two cases have this number"] * 2
    assert exam.check(b"name,age\nx,1\n")[1][0][1].startswith("These columns are missing")

def test_excel_and_american_dates_read_the_same():
    a = one(records=re.sub(r"2026-06-(\d\d)(?= )", lambda m: f"6/{int(m[1])}/2026", rows()[0]["records"]), as_of="6/10/2026", case_id="PRACTICE-1"); data = "﻿".encode() + made([a]).replace(b"\n", b"\r\n")
    assert exam.check(data)[1] == [] and exam.answer([a])[0]["says"] == exam.answer([one()])[0]["says"]

def test_faith_reads_each_case_and_says_what_it_would_tell_somebody():
    got = {x["case_id"]: x for x in exam.answer(rows())}; kinds = {k: [y["kind"] for y in x["says"]] for k, x in got.items()}; assert not any(x["couldnt"] for x in got.values())
    assert kinds == {"PRACTICE-1": [], "PRACTICE-2": ["first_visit_late"], "PRACTICE-3": ["scores_contradict"] * 4, "PRACTICE-4": ["diagnosis_not_in_doctors_record"], "PRACTICE-5": ["visit_note_out_of_window"], "PRACTICE-6": []}
    assert "sit to stand 6" in got["PRACTICE-3"]["says"][0]["what"].lower() and got["PRACTICE-2"]["says"][0]["who"] == "Intake"

def test_each_case_is_worked_alone():
    """The answer for one case is the same with a hundred others in the file or none."""
    l = rows(); many_ = [dict(r, case_id=f"EXAM-{i}") for i, r in enumerate(l * 4, 1)]; got = exam.answer(many_); assert [x["says"] for x in got[:6]] == [x["says"] for x in got[6:12]] == [x["says"] for x in exam.answer(l)]

def test_faith_is_never_handed_an_answer(room, monkeypatch):
    exam.take("july", PRACTICE); q = json.dumps(exam.got("july", "questions")); assert not any(a in q for a in cases.ANSWERED) and "January, and it has to be" not in q and len(exam.got("july", "answers")) == 6
    seen = []; real = exam.answer; monkeypatch.setattr(exam, "answer", lambda r, *a: (seen.extend(r), real(r, *a))[1]); exam.run("july"); assert len(seen) == 6 and all(set(r) == set(cases.ASKED) for r in seen)
    for root, _, files in os.walk(os.path.join(HERE, "faith")):          # only the founder's page asks for the exam, and nothing FAITH works out with does
        for f in files:
            if f.endswith(".py"):
                t = open(os.path.join(root, f), encoding="utf-8").read(); assert not re.search(r"^\s*(?:from|import) exam\b", t, re.M) or f == "outside.py", f

def test_the_answers_stay_shut_until_faith_is_sealed_and_then_it_cant_run_again(room):
    with pytest.raises(exam.Wrong, match="no cases"): exam.run("july")
    exam.take("july", PRACTICE)
    with pytest.raises(exam.Wrong, match="stay shut"): exam.opened("july")
    exam.run("july")
    with pytest.raises(exam.Wrong, match="sealed"): exam.run("july")
    with pytest.raises(exam.Wrong, match="new exam"): exam.take("july", PRACTICE)
    assert len(exam.opened("july")) == 6 and exam.got("july", "opened")
    with pytest.raises(exam.Wrong, match="practice now"): exam.run("july")
    p = os.path.join(exam.folder("july"), "said.json"); s = json.load(open(p)); s["says"][0]["says"] = [dict(kind="x", what="Changed afterward", who="", closes="", since="", more=[])]; json.dump(s, open(p, "w"))
    with pytest.raises(exam.Wrong, match="changed after it was sealed"): exam.opened("july")

def test_answers_can_come_later_and_by_themselves(room):
    exam.take("july", made([dict(r, **{c: "" for c in cases.ANSWERED}) for r in rows()])); exam.run("july")
    with pytest.raises(exam.Wrong, match="6 cases have no answer yet"): exam.opened("july")

def test_nothing_is_caught_until_a_person_says_it_is(room):
    exam.take("july", PRACTICE); exam.run("july"); exam.opened("july"); c = exam.count("july"); assert (c["wrong"], c.get("caught", 0), c["missed"], c["clean"], c["alone"], c["false"]) == (4, 0, 4, 2, 2, 7) and len(c["waiting"]) == 4
    with pytest.raises(exam.Wrong, match="4 cases still need a person"): exam.finish("july")
    with pytest.raises(exam.Wrong, match="license"): exam.decide("july", "PRACTICE-2", "Builder", 0)
    with pytest.raises(exam.Wrong, match="isn't one of the lines"): exam.decide("july", "PRACTICE-2", "RN", 5)
    for i in (3, 4, 5): exam.decide("july", f"PRACTICE-{i}", "RN", 0, real=(1, 2, 3) if i == 3 else ())          # the four scores are one problem told four ways, and it takes a person to say so
    exam.decide("july", "PRACTICE-2", "RN", -1); c = exam.count("july"); assert (c["caught"], c["missed"], c["false"]) == (3, 1, 1) and c["unsafe"] == [dict(case="PRACTICE-2", looked=None)]
    with pytest.raises(exam.Wrong, match="every unsafe miss first"): exam.finish("july")
    exam.decide("july", "PRACTICE-2", "RN", -1, looked="It named the wrong day"); r = exam.finish("july"); assert (r["caught"], r["missed"], r["false_alarms"], r["left_alone"], r["unsafe_missed"], r["unsafe_looked_at"], r["counts_for_a_release"]) == (3, 1, 1, 2, 1, 1, "no")
    with open(exam.RESULTS, encoding="utf-8") as h: t = h.read(); assert [r["state"] for r in exam.on_file("july")] == ["Sealed", "Opened", "Finished"] and "PRACTICE" not in t and "January" not in t
    with pytest.raises(exam.Wrong, match="finished"): exam.decide("july", "PRACTICE-2", "RN", 0)

def test_a_flag_on_a_clean_case_is_false_until_somebody_shows_its_real(room):
    late = dict(rows()[1], is_something_wrong="No", what_is_wrong="", would_missing_it_be_unsafe=""); exam.take("july", made([late])); exam.run("july"); exam.opened("july"); assert exam.count("july")["false"] == 1 and not exam.count("july").get("alone")
    exam.decide("july", "PRACTICE-2", "RN", real=[0]); c = exam.count("july"); assert (c["false"], c["alone"], c["true"]) == (0, 0, 1)          # it said something, and it was right. That isn't leaving the case alone
    r = exam.finish("july"); assert (r["nothing_wrong"], r["left_alone"], r["flag_was_true"], r["false_alarms"]) == (1, 0, 1, 0); l, = exam.on_file("july", "Finished"); assert (l["left_alone"], l["flag_was_true"], l["false_alarms"]) == ("0", "1", "0")

def test_only_100_outside_cases_in_the_right_mix_count_for_a_release(room):
    def through(name, l):
        exam.take(name, made(l)); exam.run(name)
        for x in exam.opened(name):
            if x["wrong"]: exam.decide(name, x["q"]["case_id"], "RN", 0)
        return exam.finish(name)
    r = through("big", many(100, 40)); assert (r["counts_for_a_release"], r["caught"], r["left_alone"], r["why_not"]) == ("yes", 40, 60, "")
    r = through("few", many(99, 40, 101)); assert r["counts_for_a_release"] == "no" and "needs 100" in r["why_not"]
    l = many(100, 0, 201); assert any("More than 7 in 10" in n for n in exam.check(made(l))[2]); r = through("clean", l); assert r["counts_for_a_release"] == "no" and "100 of 100 have nothing wrong" in r["why_not"]          # a hundred cases with nothing in them to find prove nothing

# ---- What the reviewer got past the first version of this

def test_every_day_and_name_a_person_would_write_is_read_or_asked_about():
    say = lambda line, **f: [x[2] for x in cases.heard(one(records=line, **f), cases.Staff())]
    for d in ("6/2/26", "2026-6-2", "June 2, 2026", "Jun 2 2026", "* 2026-06-02", "\u2022 6/2/2026", "6/2/2026 9:00 AM", "2026-06-02 9 am", "2026-06-02, 09:00"): assert cases.lines(d + " | Visit, RN | Seen")[0][0] == "2026-06-02", d
    assert cases.lines("2026-06-02 1:05 PM | Visit, RN | Seen")[0][1] == "13:05"
    for k, w in (("RN visit", "routine nursing visit, RN"), ("Start of care visit, RN", "start of care, RN"), ("PT evaluation visit", "therapy or discipline evaluation, PT"), ("Aide supervision visit, RN", "aide supervision, RN"), ("Refused visit, RN", "A visit that was missed"), ("Face sheet", None), ("Referral cover sheet", "A page in the chart: Referral cover sheet"), ("Page, Face sheet", "A page in the chart: Face sheet"), ("Face-to-face", "The doctor's own visit")):
        if w: assert w in say(f"2026-06-02 | {k} | Seen by the nurse")[1], k
        else: assert "isn't one of the kinds" in why(records=f"2026-06-02 | {k} | Seen")
    for t_, who in (("She's 80. Medicare, with Medicaid second.", "Traditional Medicare"), ("She's 80. Medicare, not an Advantage plan.", "Traditional Medicare"), ("She's 80. Medicare Advantage.", "Medicare Advantage"), ("She's 80. Medicaid pays.", "Medicaid")): assert f"{who} pays" in say("2026-06-02 | Visit, RN | Seen", patient_story=t_)[0], t_
    for s, w in (("Signed by Dr. Eversole on 2026-06-05", "Signed Jun 5"), ("Signed 6/5/26", "Signed Jun 5"), ("Sent 6/2/2026, signed and returned June 5, 2026", "Signed Jun 5"), ("Not signed until 2026-06-08", "Signed Jun 8"), ("Not signed", "Not signed"), ("Waiting on the doctor's signature", "Not signed"), ("Sent 2026-06-02", "Not signed")): assert w in say(f"2026-06-02 | Plan of care | Skilled nursing 1 a week for 8 weeks. {s}.")[1], s
    for s, w in (("Coverage extended to 2026-12-31", "check: active"), ("Active. No hospice, not with another agency", "check: active"), ("Coverage ended in May", "not active"), ("Active, but another agency has her open", "another agency has the case open")): assert w in say(f"2026-06-02 | Coverage check | {s}")[1], s
    assert "stage" not in str(exam.check(made([one(visit_type_or_stage="Routine nursing visit")]))[1]) and cases.the_stage("soc") == "SOC"

def test_what_the_file_itself_got_wrong_is_named_and_not_swallowed(room):
    head = ",".join(cases.COLUMNS); r = lambda n, rec: f"{n},RN,She's 80. Medicare.,{rec},2026-06-10,NURSE,No,,,,"
    with pytest.raises(exam.Wrong, match="never closes"): exam.check((head + "\n" + r("EXAM-1", '"2026-06-02 | Visit') + "\n" + r("EXAM-2", "2026-06-02 | Visit") + "\n").encode())
    _, bad, _ = exam.check((head + "\n" + 'EXAM-1,RN,She is 80. Medicare.,"2026-06-02 | Visit\nEXAM-2,RN,x",2026-06-10,NURSE,No,,,,\n').encode()); assert "EXAM-2 is inside this one" in bad[0][1]
    assert "more boxes than the form" in exam.check((head + "\n" + r("EXAM-1", "2026-06-02 | Visit, RN | Seen") + ",,extra\n").encode())[1][0][1]
    for data, w in ((b"PK\x03\x04rest", "Save As"), (b'case_id\n"' + b"a" * 200_000 + b'"\n', "too long to read")):
        with pytest.raises(exam.Wrong, match=w): exam.check(data)
    h = io.StringIO(); w = csv.DictWriter(h, cases.COLUMNS, delimiter=";"); w.writeheader(); w.writerows(rows()); assert len(exam.check(h.getvalue().encode())[0]) == 6          # saved in a country whose spreadsheets use semicolons
    with pytest.raises(exam.Wrong, match="as_of is there twice"): exam.check((head + ",as_of\n").encode())
    import time; at = time.monotonic(); exam.check(made([one(records="2026-06-02 | Referral | " + "home " * 6000)])); assert time.monotonic() - at < 3
    at = time.monotonic(); assert "has to begin with a date" in why(records=" " * 40_000 + "She" + " " * 40_000 + "fell"); assert time.monotonic() - at < 1

def test_a_case_is_used_once_whatever_name_or_number_it_comes_in_with(room):
    assert "PRACTICE-1 with another number" in exam.check(made([one(case_id="EXAM-7")]))[1][0][1]; l = many(3); again = [l[0], dict(l[0], case_id="EXAM-9", as_of="2026-06-11", patient_story=l[0]["patient_story"].upper())]; assert "same patient and records as EXAM-1" in exam.check(made(again))[1][0][1]
    exam.take("july", made(l)); assert "same patient and records as EXAM-1" in exam.take("july", made([dict(l[0], case_id="EXAM-9")]))[1][0][1]; assert "Give this one another number" in exam.take("july", made([dict(l[1], case_id="EXAM-1")]))[1][0][1] and exam.got("july", "questions")[0]["patient_story"] == l[0]["patient_story"]
    exam.take("copy", made(l)); exam.run("july"); assert "in the exam called july" in exam.take("other", made([dict(l[2], case_id="EXAM-50")]))[1][0][1]
    with pytest.raises(exam.Wrong, match="in another exam"): exam.run("copy")          # taken in before the first one ran, and still can't be worked again
    import shutil; shutil.rmtree(exam.folder("july")); os.remove(os.path.join(exam.home(), "used.json"))          # somebody takes the folder away and starts over
    with pytest.raises(exam.Wrong, match="already on file"): exam.take("july", made(l))
    with pytest.raises(exam.Wrong, match="same cases in another exam"): exam.run("copy")

def test_two_runs_at_once_and_one_of_them_wins(room, monkeypatch):
    exam.take("july", PRACTICE); real = exam.answer; go = threading.Event(); monkeypatch.setattr(exam, "answer", lambda r, *a: (go.wait(5), real(r, *a))[1]); got = []
    def run():
        try: got.append(len(exam.run("july")))
        except exam.Wrong as e: got.append(str(e))
    l = [threading.Thread(target=run) for _ in range(4)]; [x.start() for x in l]; import time; time.sleep(0.5)
    with pytest.raises(exam.Wrong, match="right now"): exam.take("july", PRACTICE)          # and no case comes in while FAITH is working
    go.set(); [x.join() for x in l]; assert got.count(6) == 1 and sum("already" in str(x) for x in got) == 3 and len(exam.on_file("july")) == 1

def test_an_answer_can_come_after_the_run_and_never_change(room):
    l = many(4, 2); exam.take("july", made([dict(r, **{c: "" for c in cases.ANSWERED}) for r in l])); exam.run("july"); only = lambda r: dict({c: "" for c in cases.COLUMNS}, case_id=r["case_id"], **{c: r[c] for c in cases.ANSWERED})
    assert "no case" in exam.check(made([only(l[0])]))[1][0][1]; exam.take("july", made([only(l[0]), only(l[1])]))
    with pytest.raises(exam.Wrong, match="2 cases have no answer yet"): exam.opened("july")
    assert "The first one stays" in exam.take("july", made([dict(only(l[0]), is_something_wrong="Yes", what_is_wrong="Something", would_missing_it_be_unsafe="No")]))[1][0][1]
    exam.take("july", made(l[2:])); assert len(exam.opened("july")) == 4
    with pytest.raises(exam.Wrong, match="have been opened"): exam.take("july", made([only(l[0])]))

def test_opening_is_on_file_and_a_changed_file_is_caught(room):
    import shutil; l = many(3, 1)
    with pytest.raises(exam.Wrong, match="no cases"): exam.run("july")
    exam.take("july", made(l)); exam.run("july"); at = exam.folder("july"); keep = str(room / "keep"); shutil.copytree(at, keep)
    def tried(name, change):
        shutil.rmtree(at); shutil.copytree(keep, at); p = os.path.join(at, name); x = json.load(open(p)); change(x); json.dump(x, open(p, "w"))
        with pytest.raises(exam.Wrong, match="changed after it was sealed"): exam.opened("july")
    tried("said.json", lambda x: x["says"][0]["says"].append(dict(kind="x", what="Added afterward", who="", closes="", since=""))); tried("answers.json", lambda x: x["EXAM-1"].update(is_something_wrong="Yes")); tried("questions.json", lambda x: x[0].update(records="2026-06-02 | Visit, RN | Other"))
    shutil.rmtree(at); shutil.copytree(keep, at); os.remove(os.path.join(at, "said.json"))
    with pytest.raises(exam.Wrong, match="sealed"): exam.run("july")
    shutil.rmtree(at); shutil.copytree(keep, at); exam.opened("july"); assert [r["state"] for r in exam.on_file()] == ["Sealed", "Opened"]; os.remove(os.path.join(at, "opened.json"))          # opened and dropped, with the mark taken away
    with pytest.raises(exam.Wrong, match="practice now"): exam.run("july")
    p = os.path.join(at, "answers.json"); x = json.load(open(p)); x["EXAM-1"]["what_closes_it"] = "Changed"; json.dump(x, open(p, "w"))
    with pytest.raises(exam.Wrong, match="changed after"): exam.finish("july")
    open(os.path.join(at, "about.json"), "w").write('{"name": "ju')
    with pytest.raises(exam.Wrong, match="cut short"): exam.got("july", "about")

def test_a_count_never_leans_faiths_way(room, monkeypatch):
    real = exam.answer; monkeypatch.setattr(exam, "answer", lambda r, *a: [dict(x, says=[], couldnt=["visits"]) if x["case_id"] == "EXAM-1" else x for x in real(r, *a)])          # one clean chart it couldn't work out
    late = dict(many(3, 1)[2], case_id="EXAM-4", patient_story="Patient 4. " + rows()[1]["patient_story"], is_something_wrong="No", what_is_wrong="", would_missing_it_be_unsafe=""); exam.take("july", made([*many(3, 1), late])); exam.run("july"); exam.opened("july"); c = exam.count("july"); assert (c["clean"], c["alone"], c["couldnt"], c["false"]) == (3, 1, 1, 2)
    with pytest.raises(exam.Wrong, match="nothing is wrong here"): exam.decide("july", "EXAM-4", "RN", 0)          # a false alarm on a clean case can't be called the writer's problem
    exam.decide("july", "EXAM-3", "RN", 0); exam.decide("july", "EXAM-4", "RN"); r = exam.finish("july"); assert (r["caught"], r["false_alarms"], r["left_alone"], r["couldnt_work_out"]) == (1, 1, 1, 1)

def test_no_decision_is_lost_and_an_exam_ends_once(room):
    l = many(30, 30); exam.take("july", made(l)); exam.run("july"); exam.opened("july"); out = []
    def go(f):
        try: out.append(f())
        except exam.Wrong as e: out.append(e)
    t = [threading.Thread(target=go, args=(lambda i=i: exam.decide("july", f"EXAM-{i}", "RN", 0),)) for i in range(1, 31)]; [x.start() for x in t]; [x.join() for x in t]; assert len(exam.got("july", "decided")) == 30 and exam.count("july")["caught"] == 30
    t = [threading.Thread(target=go, args=(lambda: exam.finish("july"),)) for _ in range(6)]; [x.start() for x in t]; [x.join() for x in t]; assert len(exam.on_file("july", "Finished")) == 1

def test_small_things_that_came_out_wrong(room):
    exam.take("july", made(many(1)), "A practice run"); assert not any("nothing wrong" in n for n in exam.check(made(many(1)))[2]); exam.take("july", made(many(2)[1:])); assert exam.got("july", "about")["what_for"] == "A practice run"          # one case never tells its answer, and a second file keeps the purpose
    exam.take("sum", made(many(1, 0, 5)), "=1+1"); exam.run("sum"); assert exam.on_file("sum")[0]["for"] == "'=1+1"

def test_the_founder_does_it_all_from_the_screen(room, cody, staff):
    send = lambda data, name="July release": cody.c.post("/assurance/exam/take", data=dict(csrf=cody.csrf, name=name, what_for="A practice run", file=(io.BytesIO(data), "cases.csv")), content_type="multipart/form-data")
    assert "Nobody outside has tested FAITH yet" in cody.text("/assurance/exam") and "can't be read" not in said(send(PRACTICE)); up = "/assurance/exam/july-release"
    assert "Nothing was kept" in said(send(made([one(case_id=f"PRACTICE-{i}", as_of=f"soon {i}", patient_story=f"Patient {i}, 80 years old. Medicare.") for i in range(1, 51)]), "bad one")) and cody.get("/assurance/exam/bad-one").status_code == 404
    h = cody.text("/assurance/exam"); assert "What to fix in bad-one" in h and all(f"soon {i}\u201d isn&#39;t a day" in h or f"soon {i}\u201d isn't a day" in h for i in range(1, 51))          # every one of the 50, not the first few
    h = cody.text(up); assert "January, and it has to be" not in h and "Have FAITH work them" in h and "Pick the file" in said(cody.post("/assurance/exam/take", name="x")) and "A visit that was made: start of care, RN, all ten function scores" in cody.text(up + "?case=PRACTICE-1") and "January 12" not in h and "on Jan 12, 2026" in cody.text(up + "?case=PRACTICE-5")
    assert "stay shut" in said(cody.post(up + "/open")) and "FAITH worked 6 cases" in said(cody.post(up + "/run")) and "January, and it has to be" not in cody.text(up) and "The answers are open" in said(cody.post(up + "/open"))
    h = cody.text(up + "?case=PRACTICE-5"); assert "from January, and it has to be within 90 days" in h and "The visit was Jan 12" in h and "Read the records" in h
    assert "Say which line it is" in said(cody.post(up + "/decide", case="PRACTICE-5", same="", by="RN")) and "4 cases still need a person" in said(cody.post(up + "/finish"))
    for x in ("\u00b2", "--1", "9" * 5000): assert "isn&#39;t one of the lines" in (t := said(cody.post(up + "/decide", case="PRACTICE-5", same=x, by="RN"))) or "isn't one of the lines" in t
    assert "nothing is wrong here" in said(cody.post(up + "/decide", case="PRACTICE-1", same="0", by="RN"))
    for i in (2, 3, 4, 5): assert said(cody.post(up + "/decide", case=f"PRACTICE-{i}", same="0", by="RN", **({"real": ["1", "2", "3"]} if i == 3 else {}))).startswith("faith_said=Saved.")
    t = said(cody.post(up + "/finish")); assert "4 of 4 caught, 0 false alarms" in t and "doesn't count for a release" in t
    assert "Doesn&#39;t count" in cody.text("/assurance/exam") and "This exam is finished" in cody.text(up) and "practice cases are in it" in cody.text("/assurance/exam").lower()
    for f, w in (("case-form.csv", "case_id,written_by_license"), ("practice-cases.csv", "PRACTICE-1"), ("guide.md", "For writers")): assert w in cody.text("/assurance/exam/file/" + f)
    assert cody.get("/assurance/exam/file/results.csv").status_code == 404
    assert "taken in" in said(send(made(many(2)), "cut")); open(os.path.join(exam.folder("cut"), "about.json"), "w").write("{"); assert "missing or can&#39;t be read" in cody.text("/assurance/exam") and "cut short or changed" in cody.text("/assurance/exam/cut") and "Have FAITH work them" in cody.text("/assurance/exam/cut")          # about.json only says what the exam is for, so losing it stops nothing
    for role in ("Administrator", "Quality lead", "RN"):
        p = staff(role); assert all(p.get(u).status_code == 403 for u in ("/assurance/exam", up, "/assurance/exam/file/guide.md")) and all(p.post(u).status_code == 403 for u in (up + "/run", up + "/open", up + "/decide", up + "/finish", "/assurance/exam/take"))

# ---- What a second reviewer broke in the filing

def told(f, *a, **k):
    """What it says when it won't, or None when it does it."""
    try: f(*a, **k)
    except exam.Wrong as e: return str(e)
def stop(*a, **k): raise KeyboardInterrupt
def states(name=None): return [r["state"] for r in exam.on_file(name)]

def test_an_exam_that_was_killed_before_its_line_got_on_file_is_worked_again(room, monkeypatch):
    l = many(3, 1); exam.take("july", made([dict(r, **{c: "" for c in cases.ANSWERED}) if i == 2 else r for i, r in enumerate(l)]))
    with monkeypatch.context() as m:
        m.setattr(exam, "file", stop)
        with pytest.raises(KeyboardInterrupt): exam.run("july")
    p = os.path.join(exam.folder("july"), "said.json"); assert os.path.exists(p) and states() == [] and exam.stands("july") == "Cut short" and "stay shut" in told(exam.opened, "july")
    assert "already worked" in exam.take("july", made(many(1, 0, 9)))[1][0][1] and not exam.take("july", made([l[2]]))[1]          # no new case, and an answer that comes late is still kept apart
    s = json.load(open(p)); s["says"][0]["says"] = [dict(kind="x", what="Somebody wrote this", who="", closes="", since="")]; json.dump(s, open(p, "w")); exam.run("july"); assert states() == ["Sealed"] and "Somebody wrote this" not in open(p).read() and len(exam.opened("july")) == 3
    assert "practice now" in told(exam.run, "july")

def test_half_a_said_json_is_worked_again_and_an_opened_one_never_is(room, monkeypatch):
    exam.take("july", made(many(2))); at = exam.folder("july"); open(os.path.join(at, "said.json"), "w").write('{"at": "2026-'); assert exam.stands("july") == "Cut short"; exam.run("july"); assert states() == ["Sealed"]
    for mark in ("opened", "decided", "result"):          # results.csv went missing, and one mark in the folder still says somebody has read the answers, even one that can't be read
        os.remove(exam.RESULTS) if os.path.exists(exam.RESULTS) else None; p = os.path.join(at, mark + ".json"); open(p, "w").write("{"); assert "practice now" in told(exam.run, "july") and states() == []; os.remove(p)

def test_the_line_is_on_file_before_anything_opens_or_finishes_and_never_twice(room, monkeypatch):
    exam.take("july", made(many(2))); exam.run("july"); real = exam.put; full = lambda path, *a: (_ for _ in ()).throw(exam.Wrong("The disk is full")) if os.path.basename(path) in ("opened.json", "result.json") else real(path, *a)
    with monkeypatch.context() as m: m.setattr(exam, "file", stop); pytest.raises(KeyboardInterrupt, exam.opened, "july")
    assert not os.path.exists(os.path.join(exam.folder("july"), "opened.json")) and "haven't been opened" in told(exam.both, "july")          # no line, so nothing is open
    with monkeypatch.context() as m: m.setattr(exam, "put", full); assert "disk is full" in told(exam.opened, "july") and states() == ["Sealed", "Opened"]
    exam.opened("july"); assert states() == ["Sealed", "Opened"] and exam.got("july", "opened")
    with monkeypatch.context() as m: m.setattr(exam, "put", full); assert "disk is full" in told(exam.finish, "july") and states()[-1] == "Finished"
    r = exam.finish("july"); assert r["left_alone"] == 2 and exam.got("july", "result")["left_alone"] == 2 and states() == ["Sealed", "Opened", "Finished"] and "finished" in told(exam.finish, "july")

def test_a_file_that_cant_be_written_is_said_in_plain_words_everywhere(room, cody, monkeypatch, capsys):
    from exam.__main__ import main
    exam.take("july", made(many(2))); up = "/assurance/exam/july"; good = exam.RESULTS; at = exam.home
    monkeypatch.setattr(exam, "RESULTS", str(room / "gone" / "results.csv")); r = cody.post(up + "/run"); assert r.status_code == 302 and "couldn't save exam/results.csv" in said(r) and "no such file" in said(r); assert "couldn't save exam/results.csv" in told(main, ["run", "july"])
    monkeypatch.setattr(exam, "RESULTS", good); h = cody.text(up); assert "Have FAITH work them again" in h and "FAITH worked 2 cases" in said(cody.post(up + "/run")) and states() == ["Sealed"]
    real = os.replace; monkeypatch.setattr(os, "replace", lambda a, b: (_ for _ in ()).throw(OSError(28, "No space left on device"))); was = open(good, "rb").read()
    for step in ("open", "finish"): r = cody.post(f"{up}/{step}"); assert r.status_code == 302 and ("no space left" in said(r) if step == "open" else "again=" in said(r) or "Open the answers" in said(r))
    assert open(good, "rb").read() == was and not os.path.exists(good + ".new") and "no space left" in told(main, ["open", "july"]) and "no space left" in said(cody.c.post("/assurance/exam/take", data=dict(csrf=cody.csrf, name="other", file=(io.BytesIO(made(many(1, 0, 7))), "c.csv")), content_type="multipart/form-data"))
    monkeypatch.setattr(os, "replace", real); (room / "flat").write_text("x"); monkeypatch.setattr(exam, "home", lambda: str(room / "flat" / "exam")); assert "couldn't save" in told(exam.take, "new", made(many(1, 0, 20))) and cody.get("/assurance/exam").status_code == 200          # the settings folder itself is gone

def test_a_line_never_runs_into_the_one_before_it(room):
    exam.take("one", made(many(2))); exam.run("one"); p = exam.RESULTS; t = open(p, newline="").read(); open(p, "w", newline="").write(t.rstrip("\r\n")); exam.take("two", made(many(2, 0, 11))); exam.run("two"); assert [(r["name"], r["state"]) for r in exam.on_file()] == [("one", "Sealed"), ("two", "Sealed")] and len(exam.opened("two")) == 2
    b = open(p, "rb").read(); assert b.endswith(b"\r\n") and b.count(b"\r\n") == 4; os.chmod(p, 0o640); exam.opened("one"); assert os.stat(p).st_mode & 0o777 == 0o640
    exam.take("four", made(many(2, 0, 21))); open(p, "a").write("2026-06-01 10:00,Sealed,three,A rel"); m = told(exam.run, "four"); assert "exam/results.csv" in m and "Line 6" in m and "cut short" in m          # half a line stops everything, and nothing is marked as used
    assert not set(json.load(open(os.path.join(exam.home(), "used.json"))).values()) & {"four"} and open(p).read().endswith("A rel")

def test_one_lock_covers_every_exam_and_every_copy_of_faith(room, monkeypatch):
    line = lambda n: dict(at="2026-06-01 10:00", state="Sealed", name=n, **{"for": "x"}, cases=1, licenses="RN 1", build="b", cases_mark=exam.seal(n), said_mark=exam.seal(n)); homes = threading.local(); monkeypatch.setattr(exam, "home", lambda: str(room / homes.at)); out = []
    def go(h):
        homes.at = f"home-{h}"
        for i in range(8): out.append(told(exam.file, **line(f"x{h}-{i}")))
    t = [threading.Thread(target=go, args=(h,)) for h in range(6)]; [x.start() for x in t]; [x.join() for x in t]; assert not any(out) and len(exam.on_file()) == 48
    homes.at = "home-9"; assert "Another exam with this name" in told(exam.file, **line("x1-1")) and len(exam.on_file()) == 48

SPOILED = {"no names of columns": (lambda t: t.split("\r\n", 1)[1], "Line 1 should be the names"), "semicolons": (lambda t: t.replace(",", ";"), "not semicolons"), "a merge": (lambda t: t.replace("\r\n", "\r\n<<<<<<< HEAD\r\n", 1) + "=======\r\n>>>>>>> other\r\n", "Line 2 is a mark git left"), "the end of a merge": (lambda t: t + ">>>>>>> other\r\n", "Line 4 is a mark git left"),
    "half a line": (lambda t: t[:-90], "Line 3"), "two lines in one": (lambda t: t.rstrip("\r\n") + t.split("\r\n")[1] + "\r\n", "Line 3"), "a quote mark": (lambda t: t + '2026,"Sealed', "Line 4 has a quote mark"), "a changed state": (lambda t: t.replace("Opened", "Openned"), "Line 3 doesn't say"), "a letter from nowhere": (lambda t: t.encode() + b"\x81\xff", "Line 4 has a letter"), "columns moved": (lambda t: t.replace("at,state,name", "state,at,name"), "Line 1 should be")}
@pytest.mark.parametrize("how", SPOILED)
def test_a_spoiled_results_file_stops_everything_and_says_which_line(room, cody, how, capsys, tmp_path):
    from exam.__main__ import main
    from faith.areas import outside
    exam.take("july", made(many(2))); exam.run("july"); exam.opened("july"); exam.take("next", made(many(2, 0, 11))); change, says_ = SPOILED[how]; x = change(open(exam.RESULTS, encoding="utf-8", newline="").read()); x = x if isinstance(x, bytes) else x.encode(); open(exam.RESULTS, "wb").write(x); show = says_.replace("'", "&#39;")
    for u in ("/assurance/exam", "/assurance/exam/july", "/assurance/exam/next"): r = cody.get(u); h = r.get_data(as_text=True); assert r.status_code == 200 and "exam/results.csv can&#39;t be read" in h and show in h, u
    assert outside.results() is None          # the page about releases asks for these too, and it never goes down for them
    for name, steps in (("july", ("open", "finish", "run")), ("next", ("run",))):
        for s in steps: r = cody.post(f"/assurance/exam/{name}/{s}"); assert r.status_code == 302 and says_ in said(r) and says_ in told(main, [s, name])
    f = tmp_path / "c.csv"; f.write_bytes(made(many(1, 0, 30))); assert says_ in told(main, ["take", "third", str(f)]) and open(exam.RESULTS, "rb").read() == x and not os.path.exists(os.path.join(exam.folder("next"), "said.json"))
    capsys.readouterr(); assert main(["check", str(f)]) is False and main(["read", str(f)]) is False and capsys.readouterr().out.count(says_) == 2          # reading cases needs nothing on file, so it still works

def test_results_saved_by_a_spreadsheet_are_still_read(room, cody):
    exam.take("july", made(many(2)), "The caf\u00e9 pilot"); exam.run("july"); t = open(exam.RESULTS, encoding="utf-8", newline="").read(); assert "caf\u00e9" in t
    for b in (b"\xef\xbb\xbf" + t.encode(), t.encode("cp1252"), t.replace("\r\n", "\n").encode(), t.replace("\r\n", ",,\r\n").encode(), (t + ",,,\r\n\r\n").encode(), re.sub(r",+\r\n", "\r\n", t).encode(), t.encode() + t.split("\r\n")[1].encode()): open(exam.RESULTS, "wb").write(b); assert [r["for"] for r in exam.on_file("july")] == ["The caf\u00e9 pilot"], b[:60]
    open(exam.RESULTS, "wb").write(b"\xef\xbb\xbf" + t.encode("cp1252", "ignore")); open(exam.RESULTS, "wb").write(t.encode("cp1252")); assert "The answers are open" in said(cody.post("/assurance/exam/july/open")) and states() == ["Sealed", "Opened"] and "The caf\u00e9 pilot" in open(exam.RESULTS, encoding="utf-8").read()

def test_any_file_of_an_exam_can_be_gone_or_cut_short_and_the_page_says_which(room, cody):
    import shutil; keep = str(room / "keep"); up = "/assurance/exam/july"; at = exam.folder("july"); have = ["about", "questions", "answers"]
    for step, more in ((lambda: exam.take("july", made(many(2, 1))), None), (lambda: exam.run("july"), "said"), (lambda: exam.opened("july"), "opened"), (lambda: exam.decide("july", "EXAM-2", "RN", 0), "decided"), (lambda: exam.finish("july"), "result")):
        step(); have += [more] if more else []; s = exam.stands("july"); shutil.rmtree(keep, ignore_errors=True); shutil.copytree(at, keep); on = open(exam.RESULTS, "rb").read() if os.path.exists(exam.RESULTS) else None
        for what in have:
            for half in (None, dict(about=b"[1]", questions=b"[]", answers=b"\xff\xfe", said=b'{"at": "2026"}').get(what, b'{"name": "ju')):
                p = os.path.join(at, what + ".json"); os.remove(p) if half is None else open(p, "wb").write(half); r, l = cody.get(up), cody.get("/assurance/exam"); h = r.get_data(as_text=True); assert (r.status_code, l.status_code) == (200, 200) and "july" in l.get_data(as_text=True), (s, what, half)
                assert what + ".json" in h or what == "decided" and half is None and s != "Finished", (s, what, half)
                for go in ("run", "open", "finish"): r = cody.post(f"{up}/{go}"); assert r.status_code == 302, (s, what, half, go)
                assert states().count("Sealed") <= 1 and states().count("Finished") <= 1; shutil.rmtree(at); shutil.copytree(keep, at)          # and back to how it was
                open(exam.RESULTS, "wb").write(on) if on else os.path.exists(exam.RESULTS) and os.remove(exam.RESULTS); u = os.path.join(exam.home(), "used.json"); os.path.exists(u) and s == "Taking cases" and os.remove(u)

def test_a_lost_mark_is_put_back_and_lost_cases_are_never_worked_around(room, cody):
    exam.take("july", made(many(2, 1))); at = exam.folder("july"); up = "/assurance/exam/july"; os.remove(os.path.join(at, "answers.json")); assert "answers.json" in told(exam.run, "july") and "answers.json" in told(exam.take, "july", made(many(1, 0, 9)))          # half of what came in can't quietly become all of it
    import shutil; shutil.rmtree(at); exam.take("july", made(many(2, 1))); os.remove(os.path.join(at, "about.json")); exam.run("july"); exam.opened("july"); os.remove(os.path.join(at, "opened.json")); h = cody.text(up); assert "opened.json" in h and "Open the answers" in h and "The answers are open" in said(cody.post(up + "/open")) and states() == ["Sealed", "Opened"] and "opened.json" not in cody.text(up)
    exam.decide("july", "EXAM-2", "RN", 0); exam.finish("july"); os.remove(os.path.join(at, "result.json")); assert "Finish it again" in cody.text(up) and "1 of 1 caught" in said(cody.post(up + "/finish")) and states()[-1] == "Finished" and len(states()) == 3 and "Finish it again" not in cody.text(up)
    os.remove(os.path.join(at, "decided.json")); assert "isn&#39;t what it was when this exam was finished" in cody.text(up); shutil.rmtree(at); assert cody.get(up).status_code == 200 and "FAITH can&#39;t find them" in cody.text(up) and "already on file" in told(exam.take, "july", made(many(2, 1)))
    open(os.path.join(exam.home(), "refused.json"), "w").write('{"name": "x"'); assert cody.get("/assurance/exam").status_code == 200

def test_a_name_with_anything_odd_in_it_is_no_exam(room, cody):
    exam.take("one", made(many(1)))
    for n in ("one%0a", "one%0d%0aX: y", "One", "..", "one%00", "-one", "a" * 60, "nothing"):
        for step in ("run", "open", "finish", "decide"): assert cody.post(f"/assurance/exam/{n}/{step}", same="0", by="RN", case="EXAM-1").status_code == 404, (n, step)
        assert cody.get(f"/assurance/exam/{n}").status_code == 404, n
    r = cody.post("/assurance/exam/one/decide", same="0", by="RN", case="EXAM-1\r\nX: y"); assert r.status_code == 302 and "\n" not in r.headers["Location"] and exam.stands("one") == "Taking cases"

def test_a_flag_that_was_true_is_counted_by_itself_everywhere(room, cody, capsys):
    from exam.__main__ import main
    clean = lambda r: dict(r, is_something_wrong="No", what_is_wrong="", would_missing_it_be_unsafe=""); l = many(3, 1); exam.take("july", made([l[0], l[1], clean(l[2]), clean(many(4, 1)[3])])); exam.run("july"); exam.opened("july"); exam.decide("july", "EXAM-3", "RN", real=[0]); exam.decide("july", "EXAM-4", "RN"); c = exam.count("july"); assert (c["clean"], c["alone"], c["true"], c["false"]) == (4, 2, 1, 1)
    h = cody.text("/assurance/exam/july?case=EXAM-3"); assert "1 flagged with something true" in h and "The flag is true" in h and h.count("Left alone") == 2; main(["finish", "july"]); assert "1 false alarms. 2 of 4 clean cases left alone, and 1 flagged with something somebody says is true." in capsys.readouterr().out and "1 flagged with something true" in cody.text("/assurance/exam")

def test_a_case_that_stops_being_readable_uses_nothing_up(room, cody, monkeypatch):
    exam.take("july", made(many(2))); real = cases.parts; monkeypatch.setattr(cases, "parts", lambda r, s: (_ for _ in ()).throw(cases.Wrong("It says two things")) if r["case_id"] == "EXAM-2" else real(r, s)); monkeypatch.setattr(cases, "heard", lambda r, s: cases.parts(dict(r, case_id="EXAM-2"), s))
    assert "EXAM-2 can't be read any more" in told(exam.run, "july") and not os.path.exists(os.path.join(exam.home(), "used.json")) and exam.stands("july") == "Taking cases" and "FAITH can&#39;t read this case any more" in cody.text("/assurance/exam/july")

# ---- What the second reviewer broke in the reading

SCORES = "eating 5, oral hygiene 5, toileting hygiene 4, roll left right 4, lying to sitting 3, sit to stand 3, chair transfer 3, toilet transfer 3, walk 10 feet 3, walk 50 feet 3"
at = lambda f, *ks: (f, ks)
BROKE = [("2026-06-02", k, f, l) for k, f, l in (          # the kind of line, what to look at in the chart, and the words with what has to be there. Three dots stand for a line that has to go back, with some of what it says
    ("Visit, RN, first visit", at("assessments", "function_total"), [(re.sub(r" (\d)(?=,|$)", r" 0\1", SCORES), 36), (re.sub(r" (\d)(?=,|$)", r" - \1", SCORES), 36), (re.sub(r" (\d)(?=,|$)", r"=\1", SCORES), 36), (re.sub(r" (\d)(?=,|$)", r": \1", SCORES), 36), (SCORES.replace("eating 5", "eating 5/6"), "...a score FAITH can read"), (SCORES.replace("eating 5", "eating 7"), "...with 1 to 6"), (SCORES.replace("eating 5", "eating 5-6"), "...a score FAITH can read"), (SCORES.replace("eating 5", "eating NA"), "...leave out eating"), ("Eating 5, walk 10 feet 88", "...a score FAITH can read")]),
    ("Plan of care", at("orders", "diagnoses"), [("SN 1w8. I50.9, E11.9, Z79.4", ["I50.9", "E11.9", "Z79.4"]), ("SN 1w8. Dx: I50.9 Heart failure, E11.9 Diabetes; Z79.4 long term insulin", ["I50.9", "E11.9", "Z79.4"]), ("SN 1w8 for vitamin B12 shots", None), ("SN 1w8. Vitamin B12 every month. I50.9 Heart failure", ["I50.9"])]),
    ("Notice of admission", at("admission-notices", "sent", "reply"), [("Not sent yet", []), ("Sent 2026-06-02. Medicare rejected it", [("2026-06-02", "Rejected")]), ("Hasn't gone out", []), ("Sent 2026-06-10", [("2026-06-10", "Accepted")]), ("Sent, no answer yet", [("2026-06-02", "Waiting")]), ("Will send tomorrow", "...whether the notice went")]),
    ("Coverage check", at("eligibility-checks", "active", "other_agency_open", "hospice", "payer_id"), [("Not eligible", [(False, False, False, "PAY-1")]), ("Ineligible", [(False, False, False, "PAY-1")]), ("Expired 2026-05-31", [(False, False, False, "PAY-1")]), ("Open episode with another home health agency", [(True, True, False, "PAY-1")]), ("Switched to a Medicare Advantage plan", [(True, False, False, "PAY-2")]), ("Active. Hospice revoked", [(True, False, False, "PAY-1")]), ("Active. No other agency and no hospice", [(True, False, False, "PAY-1")])]),
    ("Approval", at("authorizations", "answer", "approved_visits"), [("Denied. 12 visits asked for, 2026-06-02 to 2026-07-30", [("Denied", None)]), ("Asked for 12 visits, 2026-06-02 to 2026-07-30. No answer yet", [(None, None)]), ("6 nursing visits and 4 therapy visits approved, 2026-06-02 to 2026-07-30", "...“10 visits in all approved, 2026-06-02 to 2026-07-30”"), ("12 visits approved, 2026-06-02 to 2026-07-30", [("Approved", 12)])]),
    ("Order", at("orders", "sent"), [("SN 1w4. It was never sent", None), ("SN 1w4. It hasn't been sent", None), ("SN 1w4. Waiting to be sent", None), ("SN 1w4. Not sent", None), ("SN 1w4. Sent 2026-06-09", "2026-06-09"), ("SN 1w4. Someone should send it", "...whether it was sent")]),
    ("Claim", at("claims", "status", "sent"), [("2026-06-02 to 2026-07-01. It hasn't been sent", [("Not sent yet", None)]), ("2026-06-02 to 2026-07-01. Ready to be sent", [("Not sent yet", None)]), ("2026-06-02 to 2026-07-01. Never sent", [("Not sent yet", None)])]),
    ("Plan of care", at("orders", "signed"), [("SN 1w8. Signed by Dr. Hale on 6/20/2026. Cert period 2026-06-02 to 2026-07-31", "2026-06-20"), ("SN 1w8. Signed by Dr. Hale on 6/20. Cert period 2026-06-02 to 2026-07-31", "...isn't a whole day"), ("SN 1w8. RN signed 2026-06-02. Dr. Hale signed 2026-06-20", "2026-06-20"), ("SN 1w8. RN signed 2026-06-02", None), ("SN 1w8. Dr. Hale refused to sign", None), ("SN 1w8. Dr. Hale hasn't signed", None), ("SN 1w8. Signature page came back blank on 2026-06-10", None), ("SN 1w8. It wasn't signed at first. Signed 2026-06-20", "2026-06-20")]),
    ("Plan of care", at("orders", "frequencies"), [("Decrease SN from 2 a week for 4 weeks to 1 a week for 4 weeks", [("SN", 1, 4)]), ("SN daily for 5 days", [("SN", 5, 1)]), ("SN daily", "...not for how long")]),
    ("Hospital stay", at("hospital-stays", "kind", "from", "to"), [("From 2026-05-27 to 2026-06-01, not observation", [("Inpatient", "2026-05-27", "2026-06-01")]), ("From 5/27 to 6/1/2026 for heart failure", [("Inpatient", "2026-05-27", "2026-06-01")]), ("Observation 2026-05-27 to 2026-05-28", [("Observation", "2026-05-27", "2026-05-28")])]),
    ("Face-to-face", at("documents", "dated"), [("Born 1946-03-04. She was seen in person on 2026-05-28 for heart failure", "2026-05-28"), ("Follow up on 2026-06-30. Seen 2026-05-28", "2026-05-28"), ("DOB 3/4/1946. Next visit 6/30/2026", "2026-06-02")]))]
SEEN = {          # what a visit's name says: the kind of visit, whether it was made, and who by. The same three dots
    "Visit, RN, SOC": ("SOC", "done", "RN"), "Visit, RN, ROC": ("ROC", "done", "RN"), "Visit, RN, recert": ("RECERT", "done", "RN"), "Visit, PT, eval": ("EVAL", "done", "PT"), "Visit, RN, PRN": ("PRN", "done", "RN"),
    "Visit, RN, not made": ("NURSE", "missed", "RN"), "Visit, RN, declined": ("NURSE", "missed", "RN"), "Visit, RN, no answer at the door": ("NURSE", "missed", "RN"), "Attempted visit, RN": ("NURSE", "missed", "RN"), "Phone visit, RN": "...isn't a visit to the home",
    "Visit, RN, discharge planning": ("NURSE", "done", "RN"), "Visit, OT, tub transfer training": ("THERAPY", "done", "OT"), "Visit, RN, first visit of the week": ("NURSE", "done", "RN"), "Visit note from RN": ("NURSE", "done", "RN"), "Visit, RN, first day home": "...what kind of visit it was"}
STAFF = cases.Staff()
def chart_of(**f): return cases.chart(one(case_id="PRACTICE-9", **dict(dict(patient_story="She's 80 years old. Medicare.", as_of="2026-07-31", visit_type_or_stage="NURSE"), **f)), STAFF)
def back(records, **f):
    """What FAITH says it took from these lines, or three dots and why it won't take them."""
    try: return " ".join(t for _, _, t in cases.heard(one(case_id="PRACTICE-9", **dict(dict(patient_story="She's 80 years old. Medicare.", as_of="2026-07-31", visit_type_or_stage="NURSE"), records=records, **f)), STAFF)[1:])
    except cases.Wrong as e: return "..." + str(e)
def same(got, want): return want[3:] in got if isinstance(want, str) and want[:3] == "..." and isinstance(got, str) and got[:3] == "..." else got == want
@pytest.mark.parametrize("day, what, look, words, want", [(d, k, f, w, r) for d, k, f, l in BROKE for w, r in l])
def test_a_line_the_reviewer_saw_read_wrong_is_read_right_or_sent_back(day, what, look, words, want):
    src, names = look
    try: got = [tuple(r[k] for k in names) for r in chart_of(records=f"{day} | {what} | {words}")[src]]
    except cases.Wrong as e: got = "..." + str(e)
    else:
        if names == ("diagnoses",): got = [([x["code"] for x in g[0]] if g[0] else None,) for g in got]
        if names == ("frequencies",): got = [([(x["discipline"], x["visits_a_week"], x["weeks"]) for x in g[0]] if g[0] else None,) for g in got]
        got = got if len(names) > 1 else got[0][0]
    assert same(got, want), got
@pytest.mark.parametrize("what, want", SEEN.items())
def test_a_visits_name_says_what_kind_it_was_and_whether_it_was_made(what, want):
    try: got = [(v["visit_type"], v["status"], v["role"]) for v in chart_of(records=f"2026-06-02 | {what} | Weight 182.")["visits"]]; got = got[0] if got else None
    except cases.Wrong as e: got = "..." + str(e)
    assert same(got, want), got

@pytest.mark.parametrize("way", [r"\1 0\2", r"\1 = \2", r"\1 - \2", r"\1 (\2)"])
def test_scores_typed_another_way_reach_faith_from_a_therapists_note_too(way):
    """The practice case with four scores that don't match: FAITH only finds them by reading the therapist's own note."""
    said = lambda x: re.sub("“[^”]*”", "", json.dumps(exam.answer([x])[0]["says"], ensure_ascii=False)); r = rows()[2]; other = dict(r, records=re.sub(r"((?:eating|hygiene|right|sitting|stand|transfer|feet)) ([1-6])\b", way, r["records"])); assert other != r and said(other) == said(r)          # the same problems, and each quotes the therapist's own typing

def test_a_second_nurse_is_somebody_else_however_shes_written():
    who = [v["staff_id"] for v in chart_of(records="\n".join(f"2026-06-0{i} | {k} | Weight 182." for i, k in enumerate(("Visit, RN", "Visit, RN #2", "Visit, RN 2", "Visit, second RN", "Visit, RN2", "Visit, RN no. 2", "Visit, RN 1"), 1)))["visits"]]; assert who[0] == who[6] and set(who[1:6]) == {who[1]} and who[1] != who[0]
    assert "there's no number 40" in back("2026-06-02 | Visit, RN 40 | Seen") and "Visit, RN 2" in back("2026-06-02 | Visit, weekend RN | Seen")

STORIES = [          # who the patient is and who pays, or what the story has to say
    ("She's 78. Medicare HMO through Humana.", (78, "PAY-2", "F")), ("80 y/o woman, CHF. Medicare PPO.", (80, "PAY-2", "F")), ("80 yr old woman. Medicare.", (80, "PAY-1", "F")), ("80 yo F, CHF, lives alone, Medicare A/B", (80, "PAY-1", "F")), ("74 y/o male, s/p L TKA. UHC Medicare.", (74, "PAY-2", "M")), ("68F with ESRD on dialysis. Aetna Medicare Advantage HMO.", (68, "PAY-2", "F")),
    ("Mr. Ames is a 72-year-old man with COPD. His wife helps. Traditional Medicare.", (72, "PAY-1", "M")), ("She's 85. Medicare with a Blue Cross supplement.", (85, "PAY-1", "F")), ("She's 85. Medicare with Humana part D.", (85, "PAY-1", "F")), ("She's 80 with a BMI of 41 and an A1C of 9. Weighs 180. Medicare.", (80, "PAY-1", "F")), ("She turned 80 in May. Medicare, with Medicaid second.", (80, "PAY-1", "F")),
    ("He's 77 and cares for his wife, who has dementia. Medicare Part A and Part B.", (77, "PAY-1", "M")), ("She's 82. Had Medicare Advantage until May, now back on original Medicare.", (82, "PAY-1", "F")), ("She lives with her husband, 84 years old. She is 78 years old. Medicare.", "...more than one age, 84 and 78"), ("She's 78. Medicare and Humana.", "...names Medicare and Humana"),
    ("Pt is 91, widow, lives with daughter. Medicare and Medicaid (QMB).", "...Say which one is second"), ("She's 82. VA pays.", "...has to say who pays"), ("A 80 year old. Private insurance through work, 1st payer, Medicare 2nd.", "...the patient story says Private insurance"), ("DOB 3/4/1946. Medicare.", "...how old the patient is")]
@pytest.mark.parametrize("story, want", STORIES)
def test_a_story_says_how_old_and_who_pays_or_goes_back(story, want):
    try: p = chart_of(patient_story=story, records="2026-06-02 | Visit, RN | Weight 182.")["patients"][0]; got = p["age"], p["payer_id"], p["sex"]
    except cases.Wrong as e: got = "..." + str(e)
    assert same(got, want), got

# ---- Lines the way a nurse, a therapist, a coder and a biller type them, each checked by hand against what it means

READ = {
    # a nurse
    "2026-06-02 | Visit, RN, SOC | Pt A&O x3. BP 138/76, wt 182. 2+ edema BLE. Taught low Na diet.": "A visit that was made: start of care, RN",
    "6/2/2026 9:15 AM | Visit, RN, SOC/OASIS | Homebound, SOB w/ 20 ft.": "A visit that was made: start of care, RN",
    "2026-06-04 0900 | Visit, RN | Wt 181. Lungs clear.": "A visit that was made: routine nursing visit, RN",
    "6/4/2026 (Thursday) | Visit, RN | Wt 181. Lungs clear.": "A visit that was made: routine nursing visit, RN",
    "2026-06-09 | Visit, RN #2 | Wound 3.1 x 2.0 x 0.4 cm, no s/s infection.": "A visit that was made: routine nursing visit, RN number 2",
    "2026-06-09 | SN visit, LPN | Wt 184. Called Dr. Hale.": "A visit that was made: routine nursing visit, LPN",
    "2026-06-09 | Missed visit, RN | Pt at cardiology appt. MD notified.": "A visit that was missed: routine nursing visit, RN",
    "2026-06-09 | Visit, RN, no show | Knocked x3, called, no answer. MD notified.": "A visit that was missed: routine nursing visit, RN",
    "2026-06-09 | PRN visit, RN | Foley leaking, changed 16 fr.": "A visit that was made: as-needed visit, RN",
    "2026-06-12 | Visit, RN, ROC after hospital | Home from Mercy 6/11/2026. New order for Eliquis.": "A visit that was made: resumption of care, RN",
    "2026-06-16 | Visit, RN, aide supervision | Aide present, care plan followed.": "A visit that was made: aide supervision, RN. That's a check on the aide and nothing else, so it isn't one of the nurse's ordered visits",
    "2026-06-16 | Visit, RN, LPN supervision and wound care | Observed dressing change.": "A visit that was made: routine nursing visit and oversight of a practical nurse or assistant, RN. FAITH does nothing with “wound care”",
    "2026-06-20 | Visit, RN | Late entry, signed 6/22/2026. Wt 180.": "A visit that was made: routine nursing visit, RN, note signed Jun 22, 2026",
    "2026-06-20 | Visit, RN | Wt 180. Note not signed.": "A visit that was made: routine nursing visit, RN, note not signed",
    "2026-06-29 | Visit, RN, recert | Still needs wound care 2x a week.": "A visit that was made: recertification, RN",
    "2026-06-30 | Planned visit, RN |": "A visit that is planned: routine nursing visit, RN",
    "2026-06-20 | Visit, RN, d/c | Goals met, d/c to self and son.": "A visit that was made: discharge from the agency, RN",
    "2026-06-02 | Visit, RN, not admitted | Pt says she's not homebound, drives daily.": "A visit that was made: not admitted, RN",
    "2026-06-10 | Hospital stay | Went to ER 6/10/2026, admitted for pneumonia. Still there.": "A hospital stay, from Jun 10, 2026, still there. The reason: “Went to ER 6/10/2026, admitted for pneumonia”. FAITH does nothing with “Went to ER 2026-06-10”",
    "2026-06-15 | Hospital stay | Mercy General 6/10/2026 - 6/14/2026, COPD. Agency found out 6/15/2026.": "A hospital stay, from Jun 10, 2026 to Jun 14, 2026. The agency learned of it Jun 15, 2026. The reason: “Mercy General 6/10/2026 - 6/14/2026, COPD”",
    "2026-06-11 | Hospital stay | Observation only 6/10/2026 to 6/11/2026 for chest pain": "A hospital stay, observation only, from Jun 10, 2026 to Jun 11, 2026. The reason: “Observation only 6/10/2026 to 6/11/2026 for chest pain”",
    "2026-06-10 | Order | Verbal order from Dr. Hale: increase SN to 2w3 for wound care. Read back and verified. Signed 6/14/2026.": "An order, change of plan. Skilled nursing 2 a week for 3 weeks. Sent Jun 10, 2026, the day it was written, because it doesn't say. Signed Jun 14, 2026",
    "2026-06-10 | Order | Hold SN visits until pt is home from the hospital. Sent 6/10/2026, not signed.": "An order, change of plan. It doesn't say how often anybody comes. Sent Jun 10, 2026. Not signed. FAITH does nothing with “Hold SN visits until pt is home from the hospital”, because FAITH can't take in a service that stops or waits",
    "2026-06-10 | Order | D/C Metoprolol, start Lisinopril 10 mg daily. Signed 6/12/2026.": "An order, change of plan. It doesn't say how often anybody comes. Sent Jun 10, 2026, the day it was written, because it doesn't say. Signed Jun 12, 2026",
    "2026-06-12 | Resume care | SN 2w1 1w6. Sent and signed 6/13/2026.": "An order, resume care. Skilled nursing 2 a week for 1 week; Skilled nursing 1 a week for 6 weeks. Sent Jun 13, 2026. Signed Jun 13, 2026",
    "2026-06-16 | Coordination note | Called Dr. Hale re wt up 4 lb. No new orders.": "A page in the chart: Coordination note",
    # a therapist
    "2026-06-04 | Visit, PT, eval and treat | TUG 24 sec, gait 30 ft w/ FWW.": "A visit that was made: therapy or discipline evaluation, PT",
    "2026-06-04 | PT evaluation visit | Berg 32/56.": "A visit that was made: therapy or discipline evaluation, PT",
    "2026-06-11 | Visit, PTA | Gait training 50 ft x 2, sit to stand x 10.": "A visit that was made: routine therapy visit by an assistant, PTA",
    "2026-06-11 | Visit, OT, tub transfer training | Tub bench, min assist.": "A visit that was made: routine therapy visit by a therapist, OT. FAITH does nothing with “tub transfer training”",
    "2026-06-18 | Visit, PT, 30 day reassessment | TUG 16 sec. Goals 2 of 4 met.": "A visit that was made: therapy reassessment, PT",
    "2026-06-18 | Visit, COTA 2 | UE exercises x 15 reps.": "A visit that was made: routine therapy visit by an assistant, COTA number 2",
    "2026-06-25 | Visit, PT, discharge from one service | HEP given. RN continues.": "A visit that was made: discharge from one discipline, PT",
    "2026-06-11 | Visit, PT, cancelled | Pt had dialysis.": "A visit that was missed: routine therapy visit by a therapist, PT",
    "2026-06-11 | Speech visit, SLP | Swallow precautions reviewed.": "A visit that was made: routine therapy visit by a therapist, ST",
    "2026-06-04 | Order | PT 2w4, OT eval. Signed by Dr. Hale 6/9/2026.": "An order, change of plan. Physical therapy 2 a week for 4 weeks. Sent Jun 4, 2026, the day it was written, because it doesn't say. Signed Jun 9, 2026. FAITH does nothing with occupational therapy, because it doesn't say how often",
    "2026-06-04 | Order | PT 1w1 2w3 1w2 for gait and balance. Faxed 6/4/2026. Signed and returned 6/10/2026.": "An order, change of plan. Physical therapy 1 a week for 1 week; Physical therapy 2 a week for 3 weeks; Physical therapy 1 a week for 2 weeks. Sent Jun 4, 2026. Signed Jun 10, 2026",
    "2026-06-04 | Order | PT twice a week x 4 weeks, OT once a week x 3 weeks. Not sent.": "An order, change of plan. Physical therapy 2 a week for 4 weeks; Occupational therapy 1 a week for 3 weeks. Not sent. Not signed, because it doesn't say",
    # a coder
    "2026-06-02 | Plan of care | SN 1w9. Dx I50.32, I11.0, E11.22, N18.31. Sent 6/3/2026. Signed 6/10/2026.": "An order, plan of care. Skilled nursing 1 a week for 9 weeks. Diagnoses I50.32 with no words beside it; I11.0 with no words beside it; E11.22 with no words beside it; N18.31 with no words beside it. Sent Jun 3, 2026. Signed Jun 10, 2026",
    "2026-06-02 | 485 | SN 2w2, 1w7. Primary: I69.351 hemiplegia after stroke. Secondary: I10 hypertension. Cert 6/2/2026 - 7/31/2026. Signed 6/12/2026": "An order, plan of care. Skilled nursing 2 a week for 2 weeks; Skilled nursing 1 a week for 7 weeks. Diagnoses I69.351 hemiplegia after stroke; I10 hypertension. Certification Jun 2, 2026 to Jul 31, 2026. Sent Jun 2, 2026, the day it was written, because it doesn't say. Signed Jun 12, 2026",
    "2026-06-02 | Plan of care | SN 1w9 for B12 injections. D51.0 pernicious anemia. Signed 6/12/2026.": "An order, plan of care. Skilled nursing 1 a week for 9 weeks. Diagnoses D51.0 pernicious anemia. Sent Jun 2, 2026, the day it was written, because it doesn't say. Signed Jun 12, 2026. FAITH does nothing with “B12”, which isn't a diagnosis code",
    "2026-06-02 | Plan of care | SN 1w9. L97.421 ulcer of left heel. T1 fracture is old. Signed 6/12/2026.": "An order, plan of care. Skilled nursing 1 a week for 9 weeks. Diagnoses L97.421 ulcer of left heel. Sent Jun 2, 2026, the day it was written, because it doesn't say. Signed Jun 12, 2026",
    "2026-06-02 | Plan of care | SN 1w9. Codes: J44.1; Z99.81; Z87.891. Awaiting MD signature.": "An order, plan of care. Skilled nursing 1 a week for 9 weeks. Diagnoses J44.1 with no words beside it; Z99.81 with no words beside it; Z87.891 with no words beside it. Sent Jun 2, 2026, the day it was written, because it doesn't say. Not signed",
    "2026-06-10 | Plan of care | SN 1w9. Dx I50.9, E11.99X, Z79.4": "An order, plan of care. Skilled nursing 1 a week for 9 weeks. Diagnoses I50.9 with no words beside it; E11.99X with no words beside it; Z79.4 with no words beside it. Sent Jun 10, 2026, the day it was written, because it doesn't say. Not signed, because it doesn't say. E11.99X isn't a code Medicare knows, and FAITH takes it as it's written",
    "2026-07-30 | Recertification order | SN 1w9. M54.50. Cert period 8/1/2026 to 9/29/2026. Sent 7/30/2026.": "An order, recertification. Skilled nursing 1 a week for 9 weeks. Diagnoses M54.50 with no words beside it. Certification Aug 1, 2026 to Sep 29, 2026. Sent Jul 30, 2026. Not signed, because it doesn't say",
    "2026-06-02 | Plan of care | SN 1w9. R/O pneumonia. I50.9 CHF. Dr. Hale signed and dated 6/9/2026, received 6/11/2026.": "An order, plan of care. Skilled nursing 1 a week for 9 weeks. Diagnoses I50.9 CHF. Sent Jun 2, 2026, the day it was written, because it doesn't say. Signed Jun 9, 2026. FAITH does nothing with Jun 11, 2026 in “Dr. Hale signed and dated 2026-06-09, received 2026-06-11”",
    "2026-06-01 | Face-to-face | Seen by Dr. Hale in office 5/28/2026 for CHF exacerbation. DOB 3/4/1946. RTC 6/28/2026.": "The doctor's own visit, on May 28, 2026. FAITH does nothing with “DOB 1946-03-04”; “RTC 2026-06-28”",
    "2026-06-01 | F2F encounter | Hospitalist encounter 5/30/2026. Signed 6/1/2026.": "The doctor's own visit, on May 30, 2026",
    "2026-06-01 | Visit note from the ordering office | Telehealth visit 5/28/2026 with video for CHF.": "The doctor's own visit, on May 28, 2026",
    "2026-06-01 | Hospital discharge summary | Admitted 5/27/2026, d/c 6/1/2026. CHF. Furosemide 40 mg daily.": "A page in the chart: Hospital discharge summary",
    # a biller
    "2026-06-01 | Eligibility check | MCR A&B active. No HMO. No open HH episodes. No hospice.": "A coverage check: active",
    "2026-06-01 | Coverage check | Active with Medicare. Still open with Pinfield Home Health.": "A coverage check: active, another agency has the case open",
    "2026-06-01 | Coverage check | Part A and B active eff 3/1/2011. Prior agency discharged her 4/12/2026.": "A coverage check: active. FAITH does nothing with Mar 1, 2011 in “Part A and B active eff 2011-03-01”",
    "2026-06-01 | Coverage check | Now has Aetna Medicare Advantage as of 6/1/2026.": "A coverage check: active, and Medicare Advantage pays now",
    "2026-06-01 | Coverage check | Coverage termed 5/31/2026": "A coverage check: not active",
    "2026-06-01 | Coverage check | Hospice election 5/20/2026, still active.": "A coverage check: active, on hospice",
    "2026-06-01 | Insurance verification | Elig verified, active, no other agency": "A coverage check: active",
    "2026-06-03 | NOA | Submitted 6/3/2026, accepted 6/4/2026": "The notice of admission, sent Jun 3, 2026 and accepted. FAITH does nothing with the day Medicare answered, Jun 4, 2026",
    "2026-06-20 | NOA | Submitted 6/20/2026, 13 days late": "The notice of admission, sent Jun 20, 2026 and accepted, because it doesn't say",
    "2026-06-05 | NOA | Sent 6/3/2026. RTP'd 6/5/2026, wrong MBI.": "The notice of admission, sent Jun 3, 2026 and rejected by Medicare. FAITH does nothing with the day Medicare answered, Jun 5, 2026",
    "2026-06-08 | NOA | Biller forgot to send it": "The notice of admission hasn't been sent",
    "2026-06-04 | Notice of admission | Sent 6/4/2026, pending": "The notice of admission, sent Jun 4, 2026 and not answered yet",
    "2026-06-01 | Authorization | Humana approved 12 visits 6/2/2026-7/30/2026, auth # A88812": "The plan approved 12 visits, Jun 2, 2026 to Jul 30, 2026",
    "2026-06-01 | Prior auth | Requested 12, approved 6. 6/2/2026 to 7/15/2026.": "The plan approved 6 visits, Jun 2, 2026 to Jul 15, 2026",
    "2026-06-01 | Prior auth | Submitted 5/29/2026, pending": "Asked for, and the plan hasn't answered. Asked May 29, 2026",
    "2026-06-01 | Authorization | Denied 6/1/2026, not homebound per plan": "The plan said no",
    "2026-06-30 | Claim | DOS 6/2/2026 to 6/29/2026, billed 6/30/2026": "A claim for Jun 2, 2026 to Jun 29, 2026, sent Jun 30, 2026",
    "2026-06-30 | Final claim | 6/2/2026 to 6/29/2026. Holding for F2F.": "A claim for Jun 2, 2026 to Jun 29, 2026, on hold. FAITH does nothing with “Holding for F2F”",
    "2026-06-30 | Claim | 6/2/2026 to 6/28/2026. Sent 6/29/2026. RTP'd 6/30/2026 for missing NOA.": "A claim for Jun 2, 2026 to Jun 28, 2026, sent Jun 29, 2026, and denied Jun 30, 2026. The reason: “missing NOA”",
    "2026-06-30 | Claim | 6/2/2026 to 7/1/2026. Not billable until the plan of care is signed.": "A claim for Jun 2, 2026 to Jul 1, 2026, not sent yet",
    "2026-06-01 | Referral | CHF exacerbation, d/c home from Mercy 5/31/2026. SN and PT eval and treat. Accepted 6/1/2026.": "The referral for skilled nursing, physical therapy, home May 31, 2026, accepted Jun 1, 2026. The reason: “CHF exacerbation, d/c home from Mercy 5/31/2026”",
    "2026-06-01 | Referral | Wound care. SN. SOC 6/3/2026. Accepted by intake.": "The referral for skilled nursing, start Jun 3, 2026, accepted Jun 1, 2026. The reason: “Wound care”",
    "2026-06-01 | Referral | Wound vac. SN. We turned it down 6/2/2026, no nurse with vac training.": "The referral for skilled nursing, turned down Jun 2, 2026. The reason: “Wound vac”",
    "2026-06-01 | Referral | Hip fracture. SN, PT, OT. Still in rehab, going home 6/2/2026.": "The referral for skilled nursing, physical therapy, occupational therapy, home Jun 2, 2026. The reason: “Hip fracture”",
    "2026-06-20 | Discharge from care | Goals met": "She left the agency's care that day. FAITH does nothing with “Goals met”",
}
SENT_BACK = {          # the line, and part of the one sentence that says what to write
    "2026-06-04 | Order | PT 2w4. Signature returned 6/10/2026.": "...FAITH can't tell from “Signature returned 2026-06-10” whether the doctor signed it, and on what day. Write “Signed 2026-06-05” or “Not signed”",
    "2026-06-02 | Plan of care | SN 1w9. SN for B12 injection monthly. Signed 6/12/2026.": "...FAITH counts visits by the week, and “monthly” doesn't come to a number for each week. Write each stretch like “Skilled nursing 1 a week for 8 weeks”, or leave how often out of this case",
    "2026-07-30 | Recertification | SN 1w9.": "...isn't one of the kinds of record in the guide. Write “Visit, RN, recertification” for the visit, or “Recertification order” for the order",
    "2026-06-02 | Order | SN 9 visits over 9 weeks": "...FAITH counts visits by the week, and “9 visits over 9 weeks” doesn't come to a number for each week. Write each stretch like “Skilled nursing 1 a week for 8 weeks”, or leave how often out of this case",
    "2026-06-02 | Plan of care | SN 1w9. I509 heart failure": "...“I509” looks like a diagnosis code with its dot left out. Write it like “I50.9”",
    "2026-06-16 | Visit, RN, aide supervision and wound care | Seen.": "...FAITH can't tell from “Visit, RN, aide supervision and wound care” whether the aide was the only reason for the visit. Write “Visit, RN, aide supervision” if so, or “Visit, RN, routine and aide supervision” if the nurse did her own work too",
    "2026-06-09 | Visit, PT | Arrived at 10, no answer at door, called x2, left note.": "...The words can say there was no visit: “Arrived at 10, no answer at door, called x2, left note”. If there wasn't, write “Missed visit, PT”. If there was, say it another way",
    "2026-06-09 | Visit, RN | Pt declined visit today, daughter called.": "...The words can say there was no visit: “Pt declined visit today, daughter called”. If there wasn't, write “Missed visit, RN”. If there was, say it another way",
    "2026-06-09 | RN visit by phone | Reviewed meds.": "...“RN visit by phone” isn't a visit to the home. Write it like “Coordination note”, or “Visit, RN” if somebody went",
    "2026-06-04 | PT eval | TUG 24 sec.": "...isn't one of the kinds of record in the guide. If somebody from the agency made a visit, write it like “Visit, PT, evaluation”. If it's a page, write it like “Page, PT eval”",
    "2026-06-04 | Visit, RN, eval | Seen.": "...“Visit, RN, eval”: an evaluation is the first visit of a therapist or a social worker. For a nurse write first visit, recertification or resumption, or leave it off for a routine visit",
    "2026-06-04 | Visit, therapist | Seen.": "...“Visit, therapist” has to say who made the visit. “therapist” can be more than one job, so write RN, LPN, PT, PTA, OT, COTA, ST, MSW or aide, like “Visit, RN”",
    "2026-06-04 | Visit, PT/OT | Seen.": "...“Visit, PT/OT” names more than one job. Each person's visit is a line of its own",
    "2026-06-25 | Visit, PT, discharge | Goals met. RN continues.": "...“Visit, PT, discharge” on Jun 25, 2026 can mean one service stopped or all of care did. Write “Visit, PT, discharge from one service” or “Visit, PT, discharge from the agency”",
    "2026-06-12 | Visit, RN | SOC. OASIS done.": "...The words begin “SOC” and the line says a routine visit. If it was one, write it like “Visit, RN, first visit”",
    "2026-06-02 | Visit, RN, SOC | Eating 5, oral hygiene 5, toileting 3": "...The function scores leave out toileting hygiene, roll left right, lying to sitting, sit to stand, chair transfer, toilet transfer, walk 10 feet, walk 50 feet. Write all ten with 1 to 6, like “eating 5, oral hygiene 5”. If one wasn't tried, leave the scores out and say so in the note",
    "2026-06-02 | Visit, RN, SOC | GG0170 sit to stand 3, chair transfer 9": "...“chair transfer 9” isn't a score FAITH can read. Write all ten with 1 to 6, like “eating 5, oral hygiene 5”. If one wasn't tried, leave the scores out and say so in the note",
    "2026-06-02 | Orders | SN 1w9": "...isn't one of the kinds of record in the guide. Write “Plan of care” if it's the plan of care, “Order” if it changes the plan, or “Home health referral order” if it came with the referral",
    "2026-06-02 | MD orders | SN 1w9": "...isn't one of the kinds of record in the guide. Write “Plan of care” if it's the plan of care, “Order” if it changes the plan, or “Home health referral order” if it came with the referral",
    "2026-06-02 | Med list | Furosemide 40 mg": "...isn't one of the kinds of record in the guide. If it's a list of medicines, write “Hospital medicine list” or “Office medicine list”. If it's another page, write it like “Page, Med list”",
    "2026-06-02 | Office visit note | CHF": "...isn't one of the kinds of record in the guide. If the doctor saw the patient, write “Face-to-face”. If it's another page, write it like “Page, Office visit note”",
    "2026-06-02 | Communication note | Called MD": "...isn't one of the kinds of record in the guide. Write “Coordination note”",
    "2026-06-02 | Patient died | At home": "...isn't one of the kinds of record in the guide. Write “Visit, RN, death at home” if somebody from the agency came, or “Discharge from care” for the day care ended",
    "2026-06-10 | Plan of care | SN 1-2 x week x 9 weeks. Signed 6/12/2026.": "...“1-2 x week” is more than one number. Write the one that has to be met, like “Skilled nursing 1 a week for 8 weeks”",
    "2026-06-10 | Plan of care | SN every other week x 8 weeks. Signed 6/12/2026.": "...FAITH counts visits by the week, and “every other week” doesn't come to a number for each week. Write each stretch like “Skilled nursing 1 a week for 8 weeks”, or leave how often out of this case",
    "2026-06-10 | Order | SN 2w4. Should be signed by 6/20/2026.": "...FAITH can't tell from “Should be signed by 2026-06-20” whether the doctor signed it, and on what day. Write “Signed 2026-06-05” or “Not signed”",
    "2026-06-10 | Order | SN 2w4. Sent for signature last week.": "...FAITH can't tell from “Sent for signature last week” whether it was sent to the doctor, and on what day. “last week” isn't a whole day. Write “Sent 2026-06-03” or “Not sent”",
    "2026-06-10 | Order | SN 2w4. MD signed 6/20.": "...FAITH can't tell from “MD signed 6/20” whether the doctor signed it, and on what day. “6/20” isn't a whole day. Write “Signed 2026-06-05” or “Not signed”",
    "2026-06-10 | Order | SN 2w4. Signed.": "...FAITH can't tell from “Signed” whether the doctor signed it, and on what day. Write “Signed 2026-06-05” or “Not signed”",
    "2026-06-01 | Coverage check | Portal down, couldn't verify": "...FAITH can't tell from “Portal down, couldn't verify” what the check found. Write “Active. No other agency and no hospice”, “Not active”, “Another agency has her open” or “On hospice”",
    "2026-06-01 | Coverage check | Another agency? Need to call.": "...FAITH can't tell from “Another agency?” whether another agency has the case open now. Write “Active. No other agency and no hospice”, “Not active”, “Another agency has her open” or “On hospice”",
    "2026-06-01 | Coverage check | Medicare is secondary to Blue Cross through her husband's job.": "...FAITH can't tell from “Medicare is secondary to Blue Cross through her husband's job” who pays first now. The exam takes Medicare, Medicare Advantage and Medicaid as the one that pays first",
    "2026-06-04 | NOA | Done 6/4/2026": "...FAITH can't tell from “Done 2026-06-04” whether the notice went, or what Medicare said. Write “Sent 2026-06-03, and Medicare accepted it”, “Sent 2026-06-03, no answer yet”, “Sent 2026-06-03, and Medicare rejected it” or “Not sent”",
    "2026-06-09 | NOA | Sent 6/4/2026, rejected. Resent 6/9/2026, accepted.": "...FAITH can't tell from “Resent 2026-06-09, accepted” how each one went. Put each time the notice was sent on a line of its own, like “Sent 2026-06-03, and Medicare rejected it”",
    "2026-06-01 | Authorization | SN 8 visits and PT 6 visits approved, 6/2/2026 to 7/15/2026": "...It has more than one count of visits, 8 and 6. FAITH keeps one count for all services together, so write it like “14 visits in all approved, 2026-06-02 to 2026-07-15” if that's what the plan gave",
    "2026-06-01 | Authorization | Approved 6/2/2026 to 7/15/2026": "...An approval has to say how many visits, and its first and last day. Write “12 visits approved, 2026-06-02 to 2026-07-30”, “Denied” or “Asked, no answer yet”",
    "2026-06-01 | Authorization | No auth needed": "...If the plan doesn't ask for an approval, leave this line out. It says “No auth needed”",
    "2026-06-30 | Claim | 6/2/2026 to 6/29/2026. Will bill 7/1.": "...FAITH can't tell from “Will bill 7/1” whether the claim went. “7/1” isn't a whole day. Write “Sent 2026-07-02”, “Not sent” or “On hold”",
    "2026-06-30 | Claim | June claim sent 6/30/2026": "...A claim has to say its first and last day, like “2026-06-02 to 2026-07-01”",
    "2026-06-10 | Hospital stay | ED visit 6/10/2026, not admitted": "...An emergency room visit with no admission isn't a hospital stay. Put it on a line like “Coordination note”. If the patient was admitted, write it like “2026-05-27 to 2026-06-01 for heart failure”, or “Admitted 2026-06-05 for pneumonia. Still there”",
    "2026-06-10 | Hospital stay | Admitted 6/10/2026. Expected home 6/20/2026.": "...FAITH can't tell from “Expected home 2026-06-20” when the stay began and ended. Write it like “2026-05-27 to 2026-06-01 for heart failure”, or “Admitted 2026-06-05 for pneumonia. Still there”",
    "2026-06-01 | Face-to-face | Seen 4/2/2026 and 5/28/2026 for CHF.": "...It has more than one day the doctor saw the patient, Apr 2, 2026 and May 28, 2026. Keep the one this note is about, like “Seen in person on 2026-06-01”",
    "2026-06-01 | Face-to-face | Not done yet. Appointment 6/10/2026.": "...FAITH can't tell from “Not done yet” whether the doctor saw the patient. If that hasn't happened, leave this line out. If it has, write “Seen in person on 2026-06-01”",
    "2026-06-01 | Referral | Wound care. SN. Discharged 5/31/2026.": "...FAITH can't tell from “Discharged 2026-05-31” the day the patient is home. Write “Home on 2026-05-31”, or leave the day out",
    "2026-06-20 | Discharge from care | Planned for 6/25/2026": "...FAITH can't tell from “Planned for 2026-06-25” whether care ended on Jun 20, 2026. Date the line the day it ended, and leave it out if it hasn't",
    "Mon 6/2/2026 | Visit, RN | Seen": "...Jun 2, 2026 is a Tuesday, and this line says Mon: “Mon 6/2/2026 | Visit, RN | Seen”. Fix the one that's wrong",
    "Date | What | Words": "...This line names the columns and isn't a record: “Date | What | Words”. Leave it out",
    "2026-06-02 | 0915 | Visit, RN | Seen": "...“0915” looks like a time. Put it beside the day, before the first bar, like “2026-06-16 09:15 | Visit, RN | Her weight is down”",
    "June 2 | Visit, RN | Seen": "...This line has a bar in it, and FAITH can't read a day at the front: “June 2 | Visit, RN | Seen”. Write the day like 2026-06-16, and leave bars out of the words",
}
@pytest.mark.parametrize("line, want", READ.items())
def test_everything_faith_takes_from_a_line_is_said_back(line, want): assert back(line) == want
@pytest.mark.parametrize("line, want", SENT_BACK.items())
def test_a_line_faith_isnt_sure_of_goes_back_with_what_to_write(line, want): assert same(back(line), want), back(line)

UNSURE = {"Order": ("SN 1w4. It should be sent soon", "SN 1w4. Signed", "SN daily"), "Coverage check": ("Need to call",), "Notice of admission": ("Done",), "Approval": ("Maybe",), "Claim": ("2026-06-02 to 2026-07-01. Will bill it soon",), "Hospital stay": ("At Mercy",), "Face-to-face": ("Not done yet",), "Referral": ("SN. Maybe accepted", "SN. Discharged 2026-05-31")}
@pytest.mark.parametrize("what, words", [(k, w) for k, l in UNSURE.items() for w in l])
def test_every_wording_a_refusal_offers_is_one_that_works(what, words):
    said_ = back(f"2026-06-10 | {what} | {words}"); assert said_[:3] == "..."; offers = re.findall("“([^”]+)”", re.split(r"\b[Ww]rite\b", said_, maxsplit=1)[1]); assert offers
    for x in offers: assert back(f"2026-06-10 | {what} | " + ("2026-06-02 to 2026-07-01. " if what == "Claim" else "") + x)[:3] != "...", x
