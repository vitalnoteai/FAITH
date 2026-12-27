# parallel: 2
"""HH-642, HH-643, HH-645. A nurse's words, from the phone to the office and back, through everything a fourth reviewer lost them in.

Eleven ways, all of them there since step 4: a smiley that stopped everything after it, a weight that took the blood pressure out, a line no version held, a pick that emptied the note, half a sentence nobody was told about the next day, and the rest. Each is done here to a real browser. The browser's side is states/words_phone.cjs."""
import json, re
import pytest
from conftest import Person
from faith import adapt, db, settings, web
from test_step12_phone import FIRST, after, clear, office, phone, sent, trial

def owner(sql, *a):
    with db.connect(settings.load(FIRST), "owner") as c: r = c.execute(sql, a); return r.fetchall() if r.description else None
def later(hours): owner("update agency_clock set now_at = now_at + make_interval(hours => %s)", hours)
def note_versions(): return [r["b"] for r in owner("select merged(body order by known_at, part_id) b, min(part_id) o from part where source = 'note-version' group by record_key order by 2")]
def go(office, tmp_path, step, **cues):
    login = trial(FIRST); office.up(FIRST); return phone(tmp_path, office, step, {**{"a day": lambda: later(24), "two hours": lambda: later(2)}, **{k.replace("_", " "): v for k, v in cues.items()}}, "words_phone", trial=login)
WAS, WEAK, HEEL, LUNGS = "Blood pressure was 88/50 when she stood up", "She was too weak to stand alone", "Left heel wound is 3 cm", "Lungs clear"

def test_a_smiley_stops_nothing_and_moves_nothing(office, tmp_path):
    x = go(office, tmp_path, "smileys"); assert x["first"]["out"] == [] and x["first"]["link"] == "online" and not any("drunk" in l for l in x["lines"])
    assert x["left"] == [] and x["then"]["out"] == [] and x["then"]["signed"] and sent(FIRST)[0] == "Raised: left leg is swollen\U0001F61F and she is scared" and note_versions()[-1]["signed_by"] and "drunk" not in json.dumps(note_versions()[-1].get("sections") or [])

def test_a_weight_added_on_a_tablet_takes_nothing_out_of_the_note(office, tmp_path):
    x = go(office, tmp_path, "second"); first = ["Blood pressure 182/104, temperature 101.4, taken at 7:30 AM", "Pain 7 of 10", HEEL + " with yellow drainage"]
    assert x["first"] == first and {k: v for k, v in x["opens"].items() if v} == dict(measured="07:30", sys="182", dia="104", temp="101.4", pain="7") and sorted(x["second"]) == sorted(x["both"]) == sorted(first + ["Weight 151 pounds", 'Patient says "My heel hurts"']) and sorted(x["took_out"]) == sorted(set(x["both"]) - {"Pain 7 of 10"})

def test_what_goes_in_the_boxes_comes_back_out(office, tmp_path):
    x = go(office, tmp_path, "boxes"); assert x["n"] == 40 and x["bad"] == []

def test_a_visit_with_only_reasons_is_still_a_note(office, tmp_path):
    x = go(office, tmp_path, "reasons"); why = {"vital_signs": "Refused. She was shouting"}
    assert x["sent"]["out"] == [] and x["sent"]["reasons"] == x["next"]["reasons"] == x["tablet"]["reasons"] == why and x["there"] == ["MU-0001-V01"] and "The office has everything you've entered" in x["sync"] and [v["decided"]["not_done"] for v in note_versions()] == [why]

def test_a_line_no_version_holds_is_there_on_the_next_device(office, tmp_path):
    x = go(office, tmp_path, "dies"); fell = "Blood pressure 88/50 standing"
    assert sorted(x["lines"]) == sorted([HEEL, fell]) and sorted(x["then"]) == sorted([HEEL, fell, "Called Dr. Tarrow"]) and x["work"]["heads"] == 1 and len(note_versions()[-1]["entries"]) == 3

def test_picking_one_of_two_versions_keeps_every_word_of_it(office, tmp_path):
    x = go(office, tmp_path, "picks"); assert x["signed"]["signed"] and x["two"]["heads"] == 2 and not x["two"]["signed"] and "Signed today" not in x["says"] and "There are two versions" in x["says"]
    assert WAS in x["compares"] and LUNGS in x["compares"] and "The other version stays" not in x["dark"] and "hasn't reached the office yet" in x["dark"] and sorted(x["dark_lines"]) == sorted(x["lines"]) == sorted(x["later"]) == sorted([WAS, HEEL, WEAK])
    assert x["then"]["heads"] == 1 and x["then"]["out"] == [] and not x["then"]["signed"] and not note_versions()[-1].get("signed_by") and sorted(x["tablet"][0]) == sorted(x["later"]) and x["tablet"][1]["heads"] == 1

def test_a_signature_the_office_never_took_isnt_one(office, tmp_path):
    x = go(office, tmp_path, "signed"); assert x["dark"] == [[HEEL], 2] and x["lines"] == [HEEL] and "Unsigned draft" in x["page"] and x["then"]["out"] == [] and x["then"]["heads"] == 1 and x["then"]["signed"] is None and x["signed"]["signed"] and x["signed"]["out"] == [] and [bool(v.get("signed_by")) for v in note_versions()].count(True) == 1

def untimed(L): assert all(re.search(r", at \d+:\d\d [AP]M$", l) for l in L if l.startswith("Patient declined")); return [re.sub(r", at \d+:\d\d [AP]M$", "", l) for l in L]          # the time that was in its box is in the line
def test_saying_something_twice_or_again_never_takes_the_first_away(office, tmp_path):
    x = go(office, tmp_path, "twice"); four = ["Patient declined the insulin shot", 'Patient says "I am sick of needles"', "Patient declined the dressing change", 'Patient says "Leave my foot alone"', "Raised: daughter is worried about his breathing at night", "Raised: daughter is worried about a missing pill bottle"]
    half = "Daughter Ann says she stopped the water pill on Friday"; assert sorted(untimed(x["four"])) == sorted(four) and "You have words that aren't saved" in x["asks"] and x["box"] == half and x["now"] == HEEL + "." and any(half in l for l in x["saved"]) and "This takes the place of" in x["hint"]
    taught = "Taught her daughter how to change the dressing"; assert HEEL in x["emptied"] and taught in x["emptied"] and HEEL not in x["changed"] and "Left heel wound is 4 cm" in x["changed"] and taught in x["changed"] and sorted(x["tablet"]) == sorted(x["changed"])

def test_half_a_sentence_is_said_out_loud_the_next_day(office, tmp_path):
    def away(): owner("with b as (insert into batch(name, added_by) values ('Moved', 'CODY') returning batch_id) insert into part (source, record_key, patient_id, branch, known_at, body, batch_id) select 'visits', 'MU-0001-V01', 'MU-0001', 'North', now_at, '{\"staff_id\": \"EMP-002\"}', batch_id from agency_clock, b"); owner("delete from part where source = 'visits' and record_key = 'MU-0001-V01' and body ? 'arrived'")
    x = go(office, tmp_path, "half", given_away=away); half = "She fell on Tuesday and told nobody"
    assert x["there"] == x["tablet"] == ["MU-0001-V01"] and "Typed, and never saved" in x["sync"] and half in x["sync"] and "The office has everything" not in x["sync"] and x["box"] == half and "A visit has no note yet" in x["inbox"]
    assert x["gone"] == [] and half in x["first"] and "Copy" in x["sheet"] and half in x["sheet"] and half not in x["thrown"] and sent(FIRST) == []

def test_a_phone_from_before_the_update_brings_its_waiting_note(office, tmp_path):
    x = go(office, tmp_path, "older"); assert "still on this device" in x["dark"] and "FAITH was updated" in x["gate"] and "1 thing here" in x["gate"]
    assert x["box"] == "and half a sen" and x["lines"] == [HEEL.replace("Left", "Real work: left")] and x["drawers"] == [f"faith|{settings.load(FIRST)['copy']}|EMP-001"] and x["sent"]["link"] == "online" and sent(FIRST) == ["Real work: left heel wound is 3 cm."] and "FAITH was updated" not in x["next"]

def test_a_correction_stays_with_the_note_it_was_written_for(office, tmp_path):
    login = trial(FIRST); later(24 * 9); office.up(FIRST); x = phone(tmp_path, office, "corrections", {}, "words_phone", trial=login)
    assert x["other"] == [True, ""] and x["kept"] == ["The wound was 5 cm, not 3.", "I read the ruler wrong"] and "The wound was 5 cm" in x["sync"]

def test_half_typed_words_count_when_a_trial_is_cleared(office, tmp_path):
    x = go(office, tmp_path, "typed", clear=lambda: clear(office, FIRST)); said = "She told me that she fell on Tuesday night and nobody came until the morning."
    assert said.startswith(x["box"]) and len(x["box"]) > 45 and "2 things" in x["asks"] and "She told me" not in x["asks"] and "She pulled her arm away" in x["reads"] and x["box"] in x["reads"] and "Typed, and never sent" in x["reads"]

def test_a_day_that_comes_down_while_she_signs_changes_nothing_she_wrote(office, tmp_path):
    x = go(office, tmp_path, "pulled"); assert len(x["before"]) == 4 and x["after"] == x["later"] == x["before"] and x["then"]["signed"] and x["then"]["out"] == [] and x["old"][0] == 0 and any("Yellow drainage" in l for l in x["old"][1]) and len(x["old"][1]) == 5

def test_one_thing_the_office_cant_take_holds_up_nothing_else(office, tmp_path):
    x = go(office, tmp_path, "refused"); smell = "Called Dr. Tarrow about the smell"; kinds = [k for k, why in x["first"]["out"]]
    assert "entry" in kinds and all(why for _, why in x["first"]["out"]) and HEEL in x["lines"] and "The office said no to these" in x["sync"] and "The office has everything" not in x["sync"] and smell in x["sheet"] and x["box"] == smell + "."
    assert x["then"]["out"] == [] and sorted(x["later"]) == sorted([HEEL, smell, "Changed the dressing"]) and sorted(set(sent(FIRST))) == sorted([HEEL + ".", smell + ".", "Changed the dressing."])

def test_a_page_that_holds_the_only_copy_asks_before_it_closes(office, tmp_path):
    x = go(office, tmp_path, "closing"); assert "Keep this page open" in x["gate"] and x["full"] and x["box"] == "Her heel is open again" and x["thrown"] and x["still"] == "and she has a fever" and "Saved on this device" not in x["says"][-120:] and x["then"]["out"] == [] and not x["after"]
    assert sent(FIRST) == ["Her heel is open again", "and she has a fever"]

# ---- The office's side, with no browser
@pytest.fixture
def dana():
    trial(FIRST); s = settings.load(FIRST); p = Person(s, "emp-001", s["staff_password"]); p.me = p.c.get("/field/api/me").get_json(); p.h = {"X-Csrf": p.me["csrf"], "X-Faith-Copy": p.me["copy"]}; p.day = lambda: p.c.get("/field/api/pack", headers=p.h).get_json(); v = p.day()["visits"][0]; at = p.day()["now"]
    p.visit = v["id"]; p.row = lambda n, kind="entry", visit=v["id"], **b: dict(uid=f"made-up-row-{n}", kind=kind, visit=visit, at=at, body=b); p.words = lambda n, t, **b: p.row(n, text=t, how="type", **b)
    def send(*rows): r = p.c.post("/field/api/sync", headers=p.h, data=json.dumps(dict(device="a phone", batch=list(rows))), content_type="application/json"); assert r.status_code == 200, r.get_data(as_text=True)[:300]; return [x["state"] for x in r.get_json()["got"]]
    p.send = send; return p

def test_nothing_a_device_sends_can_stop_what_comes_after_it(dana):
    assert dana.send(dana.words(1, "Half a smiley \ud83d here"), dana.words(2, "An empty byte \x00 here"), dana.words(3, ["not", "words"]), 7, None, dana.row(4, "version", entries="x", say=3), dana.words(5, "Pain 7 of 10")) == ["kept", "kept", "refused", "refused", "refused", "refused", "kept"]
    assert sent(FIRST) == ["Half a smiley \ufffd here", "An empty byte \ufffd here", "Pain 7 of 10"] and "\ud83d" not in repr(dana.day())

def test_what_arrives_out_of_order_waits_and_isnt_refused(dana):
    v = lambda n, *e, **b: dana.row(n, "version", entries=[dict(n=i + 1, uid=f"made-up-row-{x}") for i, x in enumerate(e)], decided={}, **b); one, two = dana.words(1, "Lungs clear."), dana.words(2, "No swelling.")
    first, second = v(3, 1), v(4, 1, 2, changes_from="made-up-row-3"); assert dana.send(second, two) == ["later", "kept"] and sent(FIRST) == ["No swelling."] and dana.send(one, two, second) == ["kept", "already here", "later"] and dana.send(first, second) == ["kept"] * 2 and dana.send(one, second) == ["already here"] * 2
    assert [x["heads"] for x in dana.day()["visits"]] == [["made-up-row-4"]]

def test_a_signature_thats_waiting_never_holds_up_the_words_it_waits_for(dana):
    v = dana.row(3, "version", entries=[dict(n=1, uid="made-up-row-1")], decided={}); s = dana.row(4, "sign", version="made-up-row-3", checksum="x"); out = dana.row(5, "leave"); assert dana.send(s, out, v, dana.words(1, "Lungs clear."), dana.row(2, "arrive", identified=True)) == ["later", "later", "later", "kept", "kept"] and dana.send(s, out, v)[2] == "kept" and dana.day()["visits"][0]["heads"] == ["made-up-row-3"]

def test_an_entry_says_which_box_it_came_from_and_what_it_replaces(dana):
    dana.send(dana.words(1, "Pain 7 of 10", key="pain"), dana.words(2, "Pain 4 of 10", key="pain", instead=["made-up-row-1"])); e = dana.day()["visits"][0]["entries"]; assert [(x["key"], x.get("instead")) for x in e] == [("pain", None), ("pain", ["made-up-row-1"])]

def test_a_place_in_a_line_is_counted_the_way_the_browser_counts():
    t = "Changed the dressing on her left heel \U0001F44D. She was too weak to stand alone."; at = len(t[:t.index("She")].encode("utf-16-le")) // 2; assert at == t.index("She") + 1
    n = adapt.draft([dict(n=1, text=t)], dict(placed={f"1:{at}": "out"}), dict(type="NURSE")); assert ["Changed the dressing" in l["text"] for l in n["lines"]] == [True] and n["unsorted"] == [] and ["weak" in x["said"] for x in n["dropped"]] == [True]
