# parallel: 2
"""HH-645. Every button does what it says and every page says what's true, on a nurse's phone and at her desk.

A fifth reviewer pressed everything, with the signal going and coming back and the office saying no, and found about twenty places where a button did nothing, a page said "Sent" and it wasn't, or her words turned up on the wrong thing. Nearly all of them had been there since step 4. Each is done here to a real browser. The browser's side is states/screens_phone.cjs."""
import json
import pytest
from faith import settings
from test_step12_phone import FIRST, after, office, phone, sent, trial
from test_step12_signed import VISIT, add
from test_step12_words import dana, later, note_versions, owner, untimed

def next_day():
    """A day on, and nobody but her has charted this visit. The made-up year has it made by then, and a real agency would only have what she sends."""
    later(24); add("visits", VISIT, dict(status="scheduled", start=None, end=None, synced_at=None))

def go(office, tmp_path, step, days=0):
    login = trial(FIRST); later(24 * days) if days else None; office.up(FIRST); return phone(tmp_path, office, step, {"a day": lambda: later(24), "next day": next_day}, "screens_phone", trial=login)
HEEL, SMELL, PAIN = "Left heel wound is 3 cm", "Called Dr. Tarrow about the smell", "Pain 7 of 10"
def between(t, a, b): return t[t.index(a):t.index(b, t.index(a))]

# ---- A button does what it says
def test_copy_one_section_at_a_time_without_leaving_review(office, tmp_path):
    x = go(office, tmp_path, "copyreview")
    assert "2 sections left to open" in x["first"] and "Open & copy" in x["first"]
    assert "128/72" in x["firstCopy"]["shown"] and x["firstCopy"]["writes"] == [x["firstCopy"]["shown"]]
    assert x["remaining"] == [{"kind": "open", "section": "skin", "n": 1}]
    assert "Copy again" in x["afterFirst"] and "1 section left to open" in x["afterFirst"] and "Sign this note" not in x["afterFirst"]
    assert x["lastCopy"]["writes"] == [HEEL + "."] and "Sign this note" in x["afterLast"]
    assert x["atReview"] and not x["changes"]

def test_adapt_offline_entry_conflict_and_section_correction(office, tmp_path):
    x = go(office, tmp_path, "adapt")
    assert "Sync pending" in x["draft"] and "sections opened" in x["draft"] and "1 question" in x["count"]
    assert x["opened"] == "#" + x["first"] and "The note has 128/72" in x["vitals"] and "128/72" not in x["skin"]
    assert not x["unresolved"]
    assert x["vitalsCopy"]["writes"] == ["Blood pressure 128/72."]
    assert not x["manualCopy"]["writes"] and x["manualCopy"]["selected"] == HEEL + "."
    assert x["skinCopy"]["writes"] == [HEEL + "."] and x["updatedLabel"] == "Copy update" and x["updateVisible"]
    assert not x["pending"]["writes"] and "Save your edits" in x["pending"]["feedback"]
    changed = x["correctedCopy"]
    assert changed["writes"] == [changed["shown"]] == [HEEL + ". No drainage observed."]
    assert not changed["signed"] and not changed["placed"]
    a = x["after"]
    assert not a["two"] and not a["signed"] and "No drainage today." in a["entries"]
    assert "No drainage observed" in a["skin"] and "No drainage today" not in a["skin"]

def test_a_question_thats_open_when_the_signal_goes_still_works(office, tmp_path):
    x = go(office, tmp_path, "dropped"); assert "Why weren't they taken" in x["open"] and x["reason"] == {"vital_signs": "She pulled her arm away"}
    for key in ("beforeSign", "signedCopy"):
        copied = x[key]
        assert copied["writes"] == [copied["shown"]] == ["Not done: She pulled her arm away."]
        assert copied["signed"] == (key == "signedCopy") and not copied["placed"]
    assert "0 of " in x["afterCopy"] and "sections confirmed" in x["afterCopy"]
    assert "Transfer to chart" in x["signed"][1] and "confirm placement" in x["signed"][1]
    assert "0 of " in x["transfer"] and "sections confirmed" in x["transfer"] and "It's in the chart" in x["transfer"]
    assert x["left"] == [] and x["signed"][0] == [] and "Signed 7:30 AM" in x["signed"][1] and x["toast"] == "Sent to Patient care manager." and [r["n"] for r in owner("select count(*) n from device_sent where kind = 'ask'")] == [1]

def test_nothing_says_sent_until_it_is(office, tmp_path):
    x = go(office, tmp_path, "sending"); fell, no = "She fell this morning and hit her head", "Now she is short of breath"
    assert x["dark"].startswith("Saved. It goes as soon as there's signal") and "Waiting to go “" + fell in x["report"] and "On the list" not in x["report"] and x["handoff"][0].startswith("Saved.") and "Waiting to go to Patient care manager" in x["handoff"][1] and "Sent to" not in x["handoff"][1]
    assert x["gone"] == [] and "On the list “" + fell in x["report2"] and "Sent to Patient care manager" in x["handoff2"] and x["slow"] == "Sending…" and x["then"] == "It's on this patient's list."
    assert x["no"].startswith("The office said no.") and "The office said no to this" in x["report3"] and "The office said no: a change for the nurse" in x["visit3"] and no in x["sheet"] and x["box"] == no and x["again"] == "It's on this patient's list." and x["left"] == [] and "The office said no" not in x["report4"]

def test_a_line_or_a_signature_the_office_refused_cant_be_missed(office, tmp_path):
    x = go(office, tmp_path, "refused"); assert f"The office doesn't have “{SMELL}.”" in between(x["can"], "Before you can sign", "This is how it reads") and x["sheet"] == "" and "The office didn't receive this entry" in x["visit"] and "1 step before you can sign" in x["review"]
    assert x["fixed"] == [] and x["sign"].startswith("The office said no.") and "Your signature didn't go through" in x["done"] and "Ready to sign" in x["done"] and "A note isn't signed" in x["inbox"] and "A note isn't signed" in x["day"] and x["opened"].startswith("#REVIEW/") and "Your signature didn't go through" in x["opens"] and "Your signature didn't go through" in x["note"]

# ---- Her boxes
def test_an_emptied_box_comes_out_of_the_note_and_a_slip_is_said(office, tmp_path):
    x = go(office, tmp_path, "boxes"); assert x["pain"][:2] == [[PAIN], []] and x["empty"] == "Nothing is entered yet." and x["seen"] == [[HEEL], []]
    assert [(s[1], "looks like a slip" in s[0], s[2]) for s in x["slips"]] == [(w, True, []) for w in ("98-6", "9..8", "98e")]

def test_two_questions_in_one_part_each_keep_their_own_words(office, tmp_path):
    x = go(office, tmp_path, "questions"); a, b = "answer:medicines:empty", "answer:medicines:rule:bottles"; pill, saw = "She takes a water pill", "I saw all nine bottles"
    assert x["keys"] == {a: "", b: ""} and x["one"] == {a: pill, b: ""} and pill in x["sync"] and saw in x["sync"] and x["at"].endswith("/medicines") and x["both"] == {a: pill, b: saw} and pill in x["saved"] and saw not in x["saved"] and x["left"] == {b: saw}

def test_a_thing_that_got_done_after_all_isnt_also_not_done(office, tmp_path):
    x = go(office, tmp_path, "overturned"); why = "She was asleep when I came"; said = {"interventions": why}
    assert x["done"] == [{}, said, [[1, "", False]]] and why in x["part"] and "It still wasn't done" in x["part"] and why not in x["sign"] and "No skilled need" not in x["sign"]
    assert x["back"] == [said, {}, [[1, why, False]]] and x["later"][0] == {} and x["later"][2] == [[1, "", False]] and "not_done" not in {k for k, v in note_versions()[-1]["decided"].items() if v}

def test_no_skilled_need_is_only_said_when_she_says_it(office, tmp_path):
    x = go(office, tmp_path, "need"); why = "Only here to drop off supplies"; assert ["interventions", "need", ""] in x["asks"] and x["say"] == {"need": why} and "No skilled need today: " + why in x["sign"] and "Take that back" in x["part"] and x["left"] == []
    text = [r["t"] for r in owner("select body->>'text' t from record where source = 'documents' and patient_id = 'MU-0001'")]; assert [t for t in text if "No skilled need today: " + why in t] and note_versions()[-1]["signed_by"]
    assert owner("select count(*) n from record where body::text like %s", "%no skilled need: " + why + "%")[0]["n"] == 1

def test_a_reason_typed_for_one_task_isnt_offered_for_the_next(office, tmp_path):
    x = go(office, tmp_path, "tasks"); knee = "Her knee hurt too much to get in the tub"
    assert x["second"] == "" and x["first"] == knee and knee in x["sync"] and "Today's tasks" in x["sync"] and sorted(x["lines"]) == sorted(["Dress: not done, patient said no", "Bath in the tub: not done, " + knee.replace("Her", "her")]) and "never saved" not in x["after"]

def test_a_visit_charted_the_next_day_keeps_its_own_day(office, tmp_path):
    x = go(office, tmp_path, "yesterday"); assert x["left"] == [] and x["times"] == ["2026-05-09T16:10:00", "2026-05-10T00:20:00", "2026-05-09T07:00:00"]
    v = owner("select body b from record where source = 'visits' and record_key = 'MU-0001-V01'")[0]["b"]; assert [v["arrived"][:16], v["left"][:16]] == [v["date"] + "T08:05", v["date"] + "T16:10"]

def test_a_tap_that_was_a_mistake_comes_off(office, tmp_path):
    x = go(office, tmp_path, "therapy"); assert x["on"] == ["a cane"] and x["off"] == [] and x["saved"][1] == ["Tired today"] and x["walk"] == ["Tired today", "Walked 40 feet with a cane"] and x["none"][1] == ["Tired today"]

# ---- Corrections, offers and messages
def test_a_second_correction_starts_from_the_first(office, tmp_path):
    x = go(office, tmp_path, "corrected", days=9); first, later_ = "The wound was 5 cm, not 3.", "It was the right heel."
    assert x["toast"].startswith("Signed on this device") and "Your correction is waiting to go" in x["waits"] and "One correction at a time" in x["second"][0] and x["second"][1] == 0 and x["gone"] == x["left"] == [] and x["newer"][0][1].endswith(first)
    old, text = x["old"]; docs = {k: (by, a, b) for k, by, a, b in x["docs"]}; one = next(k for k, v in docs.items() if v[0] == old); assert docs[one] == (old, True, False) and [v for k, v in docs.items() if k != one] == [(one, True, True)] and x["sync"][0] in x["sync"][1]

def test_throwing_a_correction_away_leaves_what_it_corrected(office, tmp_path):
    x = go(office, tmp_path, "thrown"); bp = ["Blood pressure 182/104, taken at 7:30 AM"]; assert x["first"] == x["then"] == x["later"] == bp and ["entry"] == [k for k, why in x["no"] if k == "entry"] and x["box"] == "182" and x["left"] == []

def test_words_for_one_offer_stay_with_it_and_a_draft_is_added_to(office, tmp_path):
    x = go(office, tmp_path, "inbox", days=9); assert x["other"] == "" and x["kept"] == "Only after 2 in the afternoon" and "A visit you were offered Words to scheduling: “Only after 2" in x["sync"]
    assert x["draft"] == ["I had started on this. The heel was the left one.\nThe wound was 5 cm.", "I wrote the wrong side"]

def test_sync_and_sign_out_say_what_she_typed_and_never_saved(office, tmp_path):
    x = go(office, tmp_path, "named"); assert "Ruth Ellingsworth Care handoff: “Please look at the heel wound”" in x["sync"] and x["at"] == ["#CL12/MU-0001", "Please look at the heel wound"] and "2 things you typed were never saved" in x["out"]
    assert sorted(untimed(x["lines"])) == sorted(['Patient says "It hurts"', "Patient declined BP cuff on the left arm", "Raised: INR was 4.1 at the clinic", "Raised: Dr. Tarrow never called back", "Raised: I couldn't wake her at first", "Raised: she is confused"])

# ---- At her desk
def test_a_part_shes_opened_can_take_another_line_at_the_desk(office, tmp_path):
    x = go(office, tmp_path, "desk_opened"); assert "Yellow drainage around the edge" in x["review"] and x["left"] == [] and x["ahead"] == 0

def test_a_refusal_at_the_desk_is_on_every_page_and_strands_nobody(office, tmp_path):
    x = go(office, tmp_path, "desk_refused"); assert x["toast"].startswith("The office said no.") and all("The office said no to this" in p and SMELL in p and "Throw it away" in p for p in x["pages"]) and x["next"] == "Readings saved."
    assert SMELL in x["leaves"][0] and "Leave without it" in x["leaves"][0] and x["leaves"][1].endswith("/closeout") and x["again"] == "The office has it now." and "said no" not in x["clean"] and "/adapt/" in x["url"] and SMELL in x["adapt"] and sent(FIRST).count(SMELL + ".") == 1

def test_what_she_typed_or_pressed_at_the_desk_isnt_dropped(office, tmp_path):
    x = go(office, tmp_path, "desk_typed"); cuff = "She was shouting and would not let me near her with the cuff"; assert x["scores"][0] == 10 and "Something isn't saved" in x["scores"][1] and x["scores"][2].endswith("/closeout") and x["kept"] == cuff and x["reason"] == {"vital_signs": cuff} and x["sent"] == 0 and "Call her daughter about the water pill" in x["page"]

def test_a_visit_with_only_reasons_can_be_read_at_the_desk(office, tmp_path):
    x = go(office, tmp_path, "desk_reasons"); assert "Not done: Refused everything, was shouting" in x["review"] and "Review status" in x["review"] and x["cleared"][1] == [] and "looks like a slip" in x["slip"][0] and x["slip"][1] == []

# ---- The office's side, with no browser
def test_a_note_thats_been_corrected_cant_be_corrected_from_the_old_wording(dana):
    later(24 * 9); d = owner("select record_key k, body->>'text' t from record where source = 'documents' and patient_id = 'MU-0001' and body->>'author' like 'Dana Greyling,%%' and body->>'kind' like 'Visit note%%' order by record_key")[0]
    row = lambda n, doc, text: dana.row(n, "amend", visit="MU-0001", document=doc, text=text, why="I read the ruler wrong"); assert dana.send(row(1, d["k"], d["t"] + "\nThe wound was 5 cm.")) == ["kept"] and dana.send(row(2, d["k"], d["t"] + "\nIt was the right heel.")) == ["refused"]
    new = owner("select record_key k, body->>'text' t from record where source = 'documents' and body->>'replaces' = %s", d["k"]); assert len(new) == 1 and dana.send(row(3, new[0]["k"], new[0]["t"] + "\nIt was the right heel.")) == ["kept"]

def test_what_she_wrote_back_stays_in_the_thread(dana):
    ask = dict(dana.row(1, "ask", visit="MU-0001"), body=dict(kind="Handoff", words="Her sugar was high again", to=None)); assert dana.send(ask) == ["kept"]
    owner("with b as (insert into batch(name, added_by) values ('Made up', 'CODY') returning batch_id) insert into part (source, record_key, patient_id, branch, known_at, body, batch_id) select source, record_key, patient_id, branch, known_at, jsonb_build_object('to', body->'to' || '{\"person\": \"EMP-001\"}', 'about', body->'about' || '{\"sent_by\": \"EMP-002\"}'), b.batch_id from part, b where source = 'message' and record_key = %s", ask["uid"]); assert dana.send(dana.row(2, "got", visit="MU-0001", message=ask["uid"], did="taken", words="I called her daughter")) == ["kept"]
    assert [[y["words"] for y in m["yours"]] for m in dana.day()["inbox"] if m["id"] == ask["uid"]] == [["I called her daughter"]]

def test_a_visit_shes_left_isnt_checked_into_again(office, tmp_path):
    x = go(office, tmp_path, "departed"); no = "This visit isn't happening"; assert "Check in" in x["first"] and no in x["first"] and x["toarrive"].startswith("#ARRIVAL/") and "Back to the visit" in x["inside"] and no in x["inside"]          # at the door she can still say it wasn't made
    assert "Visit summary" in x["prep"] and "Check in" not in x["prep"] and no not in x["prep"] and x["sum"][0].startswith("#DONE/") and "This visit is done" in x["sum"][1] and "Record arrival" not in x["sum"][1] and x["sum2"].startswith("#DONE/")
