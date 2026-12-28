# parallel: 2
"""HH-642, HH-643, HH-645. What happens to a note after the office says no, or after a second device has been at the same visit.

A sixth reviewer gave a visit to somebody else and back again, and then used the buttons. "Send it again" could leave a visit where nothing on it ever reached the office, a warning about a swollen leg with it, while the phone said it was on its way. Each fault they found is done here to a real browser. The browser's side is states/refused_phone.cjs."""
import json
import pytest
from faith import adapt
from test_step12_phone import FIRST, after, office, phone, sent, trial
from test_step12_words import dana, later, owner

def move(who): return lambda: owner("with b as (insert into batch(name, added_by) values ('Moved', 'CODY') returning batch_id) insert into part (source, record_key, patient_id, branch, known_at, body, batch_id) select 'visits', 'MU-0001-V01', 'MU-0001', 'North', now_at, jsonb_build_object('staff_id', %s::text), batch_id from agency_clock, b", who)
def visit():
    """The visit the way FAITH has it now: nothing from later in the made-up year, and nothing a real visit has taken the place of."""
    b = owner("select merged(p.body order by p.known_at, p.part_id) b from part p, agency_clock where p.source = 'visits' and p.record_key = 'MU-0001-V01' and p.known_at <= now_at and not exists (select from set_aside s where s.part_id = p.part_id)")[0]["b"]; return dict(status=b["status"], arrived=b.get("arrived"), left=b.get("left"), signed=b.get("note_signed"))
def versions(): return [r["b"] for r in owner("select merged(body order by known_at, part_id) b, min(part_id) o from part where source = 'note-version' group by record_key order by 2")]
def office_has():
    """The newest version there, read the way the office reads it, and any line no version holds."""
    said = {r["k"]: r["w"] for r in owner("select record_key k, body->>'words' w from part where source = 'visit-entry'")}; V = versions(); last = V[-1] if V else dict(entries=[], decided={}); held = {e["uid"] for v in V for e in v["entries"]}
    n = adapt.draft([dict(n=e["n"], text=said[e["uid"]]) for e in last["entries"]], last.get("decided") or {}, dict(type="SOC", discipline="NURSE")); return dict(lines=[l["text"] for l in n["lines"] + n["unsorted"]], loose=[w for k, w in said.items() if k not in held], reasons=(last.get("decided") or {}).get("not_done") or {}, signed=bool(last.get("signed_by")), versions=len(V))
def order(): return owner("with b as (insert into batch(name, added_by) values ('An order', 'CODY') returning batch_id) insert into part (source, record_key, patient_id, branch, known_at, body, batch_id) select 'orders', 'ORD-MADEUP-9', 'MU-0001', 'North', now_at, '{\"order_id\": \"ORD-MADEUP-9\", \"patient_id\": \"MU-0001\", \"kind\": \"Verbal order\", \"taken\": \"2026-05-05\", \"text\": \"Diabetes teaching\", \"diagnoses\": [{\"words\": \"Pressure ulcer of left heel\"}]}', batch_id from agency_clock, b")
def go(office, tmp_path, step):
    login = trial(FIRST); office.up(FIRST); one = lambda sql: lambda: (owner(sql) or [{}])[0]
    return phone(tmp_path, office, step, {"away": move("EMP-002"), "back": move("EMP-001"), "a day": lambda: later(24), "office": office_has, "order": order, "concerns": one("select count(*) n from part where source = 'concern-report'"), "scores": one("select body->'ten_items' ten_items, body->'total' total from record where source = 'function-comparison' and record_key = 'MU-0001-V01-FC'"),
        "visit": visit}, "refused_phone", trial=login)
HEEL, STAND, DOC, LUNGS, SON, FELL = "Left heel wound is 3 cm", "Blood pressure 88/50 standing", "Called Dr. Tarrow", "Lungs clear", "Her son was drunk again", "She fell on Tuesday and told nobody"
def same(x, *lines): assert x["out"] == [] and x["link"] == "online" and sorted(x["lines"]) == sorted(x["office"]["lines"]) == sorted(lines) and x["office"]["loose"] == [] and x["heads"] == [x["base"]], x

def test_sending_it_again_never_blocks_the_visit(office, tmp_path):
    x = go(office, tmp_path, "resend"); assert {k for k, why in x["refused"] if why} >= {"entry", "version", "sign"} and x["concerns"] == 1 and "Waiting on this device Nothing" in x["sync"]; same(x["then"], HEEL, STAND, *[l for l in x["then"]["lines"] if l.startswith("Raised")]); assert any("calf is swollen" in l for l in x["then"]["lines"])

def test_a_signature_never_waits_for_a_version_thats_gone(office, tmp_path):
    x = go(office, tmp_path, "resign"); assert any(k == "sign" and why for k, why in x["refused"]) and not {"version"} & {k for k, _ in x["kinds"]}; same(x["then"], HEEL, "She was too weak to stand alone", DOC); assert x["then"]["signed"] and x["then"]["office"]["signed"]

def test_a_version_thrown_away_leaves_nothing_standing_on_it(office, tmp_path):
    x = go(office, tmp_path, "ghost"); assert [k for k, why in x["refused"] if why] == ["version"]; same(x["back"], HEEL, STAND); same(x["then"], HEEL, STAND, DOC)

def test_a_new_line_never_takes_over_what_was_decided_about_an_old_one(office, tmp_path):
    x = go(office, tmp_path, "numbers"); assert sorted(x["phone"]) == sorted([HEEL, FELL]); same(x["then"], HEEL, FELL); assert sorted(x["tablet"]) == sorted([HEEL, FELL, LUNGS]) and sorted(x["both"]["lines"]) == sorted(x["both"]["office"]["lines"]) == sorted([HEEL, FELL, LUNGS])

def test_a_refusal_never_undoes_what_she_decided(office, tmp_path):
    x = go(office, tmp_path, "decided"); why = {"vital_signs": "She refused"}; assert sorted(x["back"]["lines"]) == sorted([HEEL, LUNGS]) and x["back"]["say"]["not_done"] == why; same(x["then"], HEEL, LUNGS, DOC); assert x["then"]["office"]["reasons"] == why

def test_a_visit_she_left_without_a_note_is_still_hers_the_next_day(office, tmp_path):
    x = go(office, tmp_path, "unsaved"); assert x["left"] == [] and x["visit"]["status"] == "done" and x["visit"]["left"].endswith("T07:50:00") and not x["visit"]["signed"] and x["there"] == ["MU-0001-V01"] and "A visit has no note yet" in x["inbox"] and x["box"] == FELL

def test_a_late_arrival_from_a_second_device_changes_nothing_thats_done(office, tmp_path):
    x = go(office, tmp_path, "arrivals"); assert x["phone"]["out"] == [] and x["visit"]["status"] == "done" and x["visit"]["arrived"].endswith("T07:00:00") and x["visit"]["signed"] and x["later"] == x["visit"]
    assert [k for k, why in x["tablet"][0] if why] == ["scores"] and x["tablet"][1][0].endswith("T07:00:00") and set(x["tablet"][1][1].values()) == {5} and "already in, and they add up to 50" in x["sheet"] and "2 here · 5 at the office" in x["sheet"] and x["kept"][0] == [] and x["kept"][1]["total"] == 50

def test_the_scores_on_the_second_device_can_take_the_others_place(office, tmp_path):
    x = go(office, tmp_path, "rescored"); assert x["tablet"][0] == [] and x["tablet"][1] == x["phone"] == x["office"]["ten_items"] and sorted(x["phone"].values()) == [2] * 9 + [3] and x["office"]["total"] == 21 and "Function scores Scored and compared" in x["page"]
    assert {(y["did"], y["was"]) for y in owner("select body->'settled' s from record where source = 'function-comparison' and record_key = 'MU-0001-V01-FC'")[0]["s"].values()} == {("changed", 5), ("changed", 6)}

def test_a_signature_on_an_older_version_leads_to_the_newest_one(office, tmp_path):
    x = go(office, tmp_path, "stale"); assert [k for k, why in x["refused"]] == ["sign"] and "two versions" in x["refused"][0][1] and "Send it again" not in x["first"] and x["picked"] == [] and [k for k, why in x["late"]] == ["sign"] and sorted(x["lines"]) == sorted([HEEL, LUNGS]) and "Send it again" not in x["sheet"] and "Read it, then sign" in x["page"] and LUNGS in x["page"]; same(x["then"], HEEL, LUNGS); assert x["then"]["signed"] and x["then"]["office"]["signed"]

def test_a_refused_version_stays_hers_and_never_makes_two_of_one_note(office, tmp_path):
    x = go(office, tmp_path, "hers"); why = {"medicines": "She was asleep"}; assert [k for k, w in x["refused"] if w] == ["version"] and x["back"] == why; same(x["then"], HEEL, STAND, DOC, LUNGS); assert x["then"]["office"]["reasons"] == why

def test_every_alphabet_reads_the_same_on_the_phone_and_at_the_office(office, tmp_path):
    x = go(office, tmp_path, "letters"); where = {t: s for s, t in x["where"]}; assert where["Her son Ra\u00fal helps her with the stairs"] != "diagnoses" and where["O\u2082 sat 91%"] == "assessment" and any("\u041d\u043e\u0433\u0430 \u0431\u043e\u043b\u0438\u0442. \u042f \u0443\u043f\u0430\u043b\u0430 \u0432\u0447\u0435\u0440\u0430" in t for t in where) and "\u5979\u7684\u817f\u5f88\u75db" in where
    assert x["left"] == [] and x["then"]["out"] == [] and x["then"]["signed"] and x["then"]["office"]["signed"] and sorted(x["then"]["lines"]) == sorted(x["then"]["office"]["lines"])

def test_a_new_diagnosis_is_asked_about_before_she_signs(office, tmp_path):
    x = go(office, tmp_path, "asked"); assert x["after"][0] and ["diagnoses", "Pressure ulcer of left heel"] in x["after"][0] and ["empty", "skin"] in x["after"][1] and "Skin is empty" in x["sign"] and x["then"]["out"] == [] and x["then"]["signed"] and x["then"]["office"]["signed"]

def test_the_only_thing_in_a_note_can_be_taken_back(office, tmp_path):
    x = go(office, tmp_path, "taken"); assert x["said"] == {"vital_signs": "She refused"} and not x["then"]["say"].get("not_done") and x["then"]["office"]["reasons"] == {} and x["then"]["out"] == [] and x["then"]["office"]["versions"] == 2

def test_a_line_left_out_stays_out_when_it_gets_through(office, tmp_path):
    x = go(office, tmp_path, "comesback"); same(x["then"], HEEL, LUNGS); assert SON + "." in sent(FIRST)

def test_an_old_code_still_opens_the_old_work(office, tmp_path):
    x = go(office, tmp_path, "oldcode"); old = "Real work: left heel wound is 3 cm"; assert "Older work is on this device" in x["sync"] and "never reached the office" in x["sync"] and "didn't match" in x["wrong"][0] and x["wrong"][1] == [LUNGS] and "Older work" not in x["after"] and not any(n.startswith("faith-") for n in x["drawers"])
    assert x["then"]["out"] == [] and sorted(sent(FIRST)) == sorted([old + ".", LUNGS + "."]) and x["box"] == "and half a sen" and {old, LUNGS} == set(x["then"]["lines"]) == set(x["next"])

# ---- The office's side, with no browser
def test_a_visit_keeps_its_first_arrival(dana):
    assert dana.visit == "MU-0001-V01"; day = dana.day()["visits"][0]["date"]; at = lambda n, clock, kind="arrive": dict(dana.row(n, kind, identified=True), at=f"{day}T{clock}:00"); is_ = lambda: dict(a=visit()["arrived"], s=visit()["status"])
    assert dana.send(at(1, "07:10")) == ["kept"] and dana.send(at(2, "07:25")) == ["kept"] and is_() == dict(a=f"{day}T07:10:00", s="scheduled") and dana.send(at(3, "07:05")) == ["kept"] and is_()["a"].endswith("07:05:00"); assert dana.send(at(4, "07:40", "leave")) == ["kept"] and dana.send(at(5, "07:30")) == ["kept"] and is_() == dict(a=f"{day}T07:05:00", s="done")

def test_picking_a_version_leaves_out_what_it_left_out(dana):
    dana.send(dana.words(1, "Blood pressure 188/110", key="bp"), dana.words(2, "Blood pressure 118/70", key="bp", instead=["made-up-row-1"]), dana.words(3, "Lungs clear.")); v = lambda n, ids, **d: dana.row(n, "version", entries=[dict(n=i + 1, uid=f"made-up-row-{x}") for i, x in enumerate(ids)], decided=d)
    assert dana.send(v(4, [1, 2], struck=[1]), v(5, [3])) == ["kept", "kept"] and dana.send(dana.row(6, "pick", version="made-up-row-4")) == ["kept"]; got = owner("select body->'entries' e from part where source = 'visit-entries' and record_key = %s order by part_id desc limit 1", dana.visit)[0]["e"]; assert [y["text"] for y in got] == ["Blood pressure 118/70"]

def test_what_stands_on_refused_words_says_so_and_doesnt_wait_forever(office, tmp_path):
    x = go(office, tmp_path, "standson"); assert x["gone"] == [False, "fine"] and [k for k, why in x["first"] if why][:1] == ["entry"] and {k for k, _ in x["then"]} >= {"entry", "version"} and all(why for _, why in x["then"]), x["then"]; assert "The office said no" in x["home"] and "Nothing is waiting" not in x["home"] and "on its way" not in x["sync"].lower() and x["sync"].startswith("#SYNC ") and "Send them all again" in x["sync"]; same(x["last"], HEEL)
