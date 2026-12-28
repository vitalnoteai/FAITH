# parallel: 3
"""HH-642, HH-643, HH-645, HH-650. The same phone and the same desk, tried by two more reviewers that hadn't seen them.

One read it for the words: a second dose left off a line, a correction that wasn't compared, a part that was taken out and stayed in the chart. The other did whole visits: PM for AM at the door, a note charted the next morning, an aide's visit, two pages open at once. Each fault they found is here, in the order a visit goes. The browser's side is in tests/states/signed_phone.cjs."""
import re
import pytest
import test_step12_signed as G
from conftest import Person
from device import Device
from faith import field, settings
from faith.field import parts_of
from test_step12_phone import FIRST, office, phone, trial
from test_step12_signed import PID, VISIT, add, all_, docs, kept, nurse, one, phone_, signs
from test_step12_words import later, owner

TASKS = ["Toileting", "Turn her every two hours", "Walk with walker"]
def an_aide():
    """The visit is an aide's, with a nurse on the case and the tasks written down."""
    owner("update person set role = 'AIDE' where person_id = 'EMP-001'"); other = owner("select person_id p from person where role = 'RN' and person_id <> 'EMP-001' order by person_id limit 1") or [{}]
    for r in owner("select record_key k from record where source = 'visits' and patient_id = 'MU-0001' and body->>'staff_id' = 'EMP-001'"): add("visits", r["k"], dict(role="AIDE", discipline="AIDE", visit_type="AIDE") if r["k"] == VISIT else dict(staff_id=other[0].get("p")))
    add("aide-plan", "MU-0001-AP1", dict(patient_id=PID, tasks=TASKS, written_by="EMP-002", written_at="2026-05-04T10:00")); add("visits", "MU-0001-V91", dict(visit_id="MU-0001-V91", patient_id=PID, date="2026-05-04", staff_id="EMP-002", role="RN", discipline="SN", visit_type="NURSE", status="done"))
def therapist(): add("visits", VISIT[:-2] + "90", dict(visit_id=VISIT[:-2] + "90", patient_id=PID, date="2026-05-04", staff_id="EMP-091", role="PT", discipline="PT", visit_type="PT", status="done"))
def go(office, tmp_path, step): return G.go(office, tmp_path, step, {"aide": an_aide, "whosaidno": therapist}.get(step, lambda: None), {"27h": lambda: later(27), "visit row": lambda: kept("visits", VISIT), "asked": lambda: dict(m=[b for b in all_("message") if (b.get("about") or {}).get("kind") == "Handoff"])})

HEEL, WEAK, FELL = "Left heel wound is 3 cm", "She was too weak to stand alone", "She fell on Tuesday and told nobody"

# ---- At the door
def test_a_time_with_the_wrong_am_or_pm_can_be_put_right(office, tmp_path):
    x = go(office, tmp_path, "wrongtime"); assert "Did you get there at 7:12 PM?" in x["odd"] and "hasn't come yet" in x["odd"] and x["wrong"][0].endswith("T19:12:00") and "Departure must follow the arrival time" in x["leave"] and "Change the arrival time" in x["leave"] and "It says 7:12 PM" in x["change"]
    assert x["why"] == ["Say why it's changing, in a few words.", "07:12"] and [t[11:16] for t in x["right"]] == ["07:12", "08:05"] * 2 and x["desk"][0] == "The time is changed." and "63 minutes on site" in x["desk"][1] and [t[11:16] for t in x["last"]] == ["07:12", "08:15"] * 2
    r = x["row"]; assert [(y["what"], y["was"][11:16], y["now"][11:16], y["why"]) for y in r["times_changed"]] == [("arrived", "19:12", "07:12", "I picked PM"), ("left", "08:05", "08:15", "It was a quarter past")] and r["start"].endswith("07:12") and r["end"].endswith("08:15") and "A time is wrong" not in x["after"]          # a signature settles them
def test_the_first_time_stays_and_a_signature_settles_it(phone_):
    d = phone_; d.add("arrive", VISIT, 0, identified=True); d.sync(); t = kept("visits", VISIT)["arrived"]; a = d.add("arrive", VISIT, 5, identified=True, fix=True, why=""); d.sync(); assert d.last[a]["state"] == "refused" and "why" in d.last[a]["why"].lower()
    b = d.add("arrive", VISIT, 9, identified=True, fix=True, why="I picked the wrong hour"); d.sync(); v = kept("visits", VISIT); assert d.last[b]["state"] == "kept" and v["arrived"] != t and v["times_changed"][0]["was"] == t; again = d.add("arrive", VISIT, 1, identified=True); d.sync(); assert kept("visits", VISIT)["arrived"] == v["arrived"], d.last[again]          # what another device says late doesn't undo it
    signs(d, m=20, base=None); c = d.add("arrive", VISIT, 90, identified=True, fix=True, why="Changed my mind"); d.sync(); assert d.last[c]["state"] == "refused" and "sign" in d.last[c]["why"] and kept("visits", VISIT)["arrived"] == v["arrived"]
def test_nobody_home_and_then_somebody_was(office, tmp_path):
    x = go(office, tmp_path, "afterall"); assert x["missed"][0] == "missed" and "I got in after all" in x["missed"][1] and "I got in after all" in x["desk"] and x["then"][0][0] == "scheduled" and x["then"][0][1] and "In visit" in x["then"][1] and "Not made" not in x["then"][1] and x["signed"]
    v = kept("visits", VISIT); assert v["status"] != "missed" and not v["missed_reason"]; h = [r["b"] for r in owner("select body b from part where source = 'visits' and record_key = %s", VISIT)]; assert any(b.get("missed_reason") for b in h)          # why it wasn't made the first time is still in its history
def test_turned_away_at_the_door_and_let_in_later(phone_):
    d = phone_; d.add("arrive", VISIT, 0, identified=True); d.sync(); first = kept("visits", VISIT)["arrived"]; d.add("missed", VISIT, 5, why="She refused at the door", told="Office, 7:35", plan="Try again at 10", at_the_door=True); d.sync(); assert kept("visits", VISIT)["status"] == "missed"
    a = d.add("arrive", VISIT, 40, identified=True, after_all=True); d.sync(); v = kept("visits", VISIT); assert d.last[a]["state"] == "kept" and v["status"] == "scheduled" and v["arrived"] > first and v["start"] == v["arrived"][:16] and not v["missed_reason"], v
def test_a_note_written_the_next_morning_is_never_given_this_mornings_time(office, tmp_path):
    x = go(office, tmp_path, "nextday"); assert x["measured"][0] == "" and "Measured at on May 5" in x["measured"][1] and "Blood pressure 142/80" in x["lines"] and x["box"][0] == "" and "Departure on May 5" in x["box"][1]
    assert x["empty"] == ["Enter the time you left.", f"#REVIEW/{VISIT}"] and x["desk"][0] == "" and "Departure on May 5" in x["desk"][1] and x["deskAt"] == "" and x["left"] == "2026-05-05T08:10:00"

# ---- What she measured
def test_a_reading_after_she_answered_is_asked_about_again(office, tmp_path):
    x = go(office, tmp_path, "tookagain"); assert x["pick"][0] == ["Pulse 88, taken at 7:30 AM", "Blood pressure 124/80 by hand cuff"] and "You said 142/80 and you said 124/80. The note has 124/80." in x["pick"][1] and x["box"] == dict(sys="", dia="", pulse="88")          # the pulse in that line was never in question
    assert "two numbers for blood pressure now" in x["again"][0] and x["again"][1] == f"#SECT/{VISIT}/vital_signs" and "Both 124/80 and 168/96" in x["again"][2] and "Nothing is in this part" not in x["again"][2]; assert x["both"] == ["Blood pressure 124/80 by hand cuff", "Blood pressure 168/96, pulse 88, taken at 7:30 AM"] and "142/80" not in x["docs"][-1][2] and all(t in x["docs"][-1][2] for t in ("124/80 by hand cuff", "168/96, pulse 88"))
def test_a_number_she_changed_isnt_put_back_by_the_page_she_typed_it_on(office, tmp_path):
    x = go(office, tmp_path, "rewords"); assert x["desk"] == ["Blood pressure 124/80, pulse 88, taken at 7:30 AM"] and x["boxes"][:2] == ["", ""] and "Already in your note Blood pressure 124/80" in x["boxes"][2] and "Not taken" not in x["boxes"][2] and "142" not in x["boxes"][2]
    assert "Blood pressure 124 / 80" in x["saved"] and "Not taken" not in x["saved"] and x["asks"] == [["pulse", ["88", "90"]]] and x["words"] == "Blood pressure 124/80, taken at 7:30 AM" and x["phone"] == ["Blood pressure 126/80, taken at 7:30 AM", "Pulse 90, taken at 7:30 AM"] and x["sys"] == ""

# ---- More than one page, and more than one device
def test_a_page_thats_behind_catches_up_before_it_does_anything(office, tmp_path):
    x = go(office, tmp_path, "behind"); assert x["tabs"][0] == 1 and sorted(x["tabs"][1]) == sorted([WEAK, "Lungs clear", HEEL]) and "isn't signed" in x["stale"][0] and "The note changed while this page was open" in x["stale"][1] and FELL in x["stale"][1]
    assert "This note was signed somewhere else" in x["signed"] and "Typed, and not in this note" in x["kept"] and "Called Dr. Tarrow about the black edge" in x["kept"] and "Tarrow" not in x["thrown"] and x["heads"] == 1
def test_the_version_she_didnt_pick_can_be_read_and_used(office, tmp_path):
    x = go(office, tmp_path, "unpicked"); assert "charted in two places" in x["two"] and "Signed 7:30 AM" in x["two"] and "1 entry" in x["two"] and all("In the version you didn't pick" in x[k] and FELL in x[k] for k in ("desk", "phone")) and FELL in " ".join(x["added"][1]) and HEEL in x["added"][1]
def test_a_note_opened_again_at_the_desk_stays_open_from_page_to_page(office, tmp_path):
    x = go(office, tmp_path, "staysopen"); assert x["shut"][0] and "This note is signed" in x["shut"][1] and "Signed 7:30 AM" in x["shut"][1] and "Unsigned" not in x["shut"][1] and x["vitals"] == [1, False] and x["saved"] == "Readings saved." and not x["note"][0] and "142/80" in x["note"][1] and "Review and sign" in x["phone"]
def test_one_sentence_about_two_things_stays_two(office, tmp_path):
    x = go(office, tmp_path, "samewords"); same = "No change since last visit"; assert ["skin", same] in x["old"] and ["medicines", same] in x["new"] and {tuple(l) for l in x["then"]} >= {("skin", same), ("medicines", same), ("skin", HEEL)} and len(x["then"]) == 4
def test_a_signed_note_with_that_sentence_somewhere_else_doesnt_cover_it(office, tmp_path):
    x = go(office, tmp_path, "samesigned"); assert x["then"]["heads"] == 2 and x["then"]["signed"]["signed"] and "Two versions of one note" in x["home"]

# ---- A correction, and what the chart still says
def test_the_chart_still_says_what_was_put_in_it_last(office, tmp_path):
    x = go(office, tmp_path, "thrice"); say = lambda new, old: f"To place {new}. The chart still says {old}. Take that out, and put this in."; assert say("RIGHT heel wound is 3 cm", HEEL) in x["one"] and say("RIGHT heel wound is 4 cm", "RIGHT heel wound is 3 cm") in x["two"] and "The chart still says RIGHT heel wound is 3 cm. Take that out, and put this in." in x["desk"]
    assert "Take it out The chart still says RIGHT heel wound is 4 cm." in x["gone"][0] and x["gone"][1] == "waiting" and "Take skin out of the chart" in x["desk2"] and "put this in" not in x["desk2"] and x["then"][0] == "arrived" and "Every part is placed" in x["then"][1]
def test_a_drafters_words_and_small_letters_are_still_compared(office, tmp_path):
    x = go(office, tmp_path, "smallwords"); right = "RIGHT heel wound is 3 cm"; assert f"The correction says this, and this note doesn't {right}" in x["sign"] and "this note still says it The left heel wound is 3 cm" in x["sign"] and right in x["box"] and "odor" not in x["box"]
def test_two_corrections_with_nothing_put_in_between_still_name_what_the_chart_says(phone_):
    d = phone_; _, (u, _), _ = signs(d); first = docs()[-1]; P = parts_of(first["text"]); sec = next(k for k, t in P.items() if HEEL in t); [d.add("placed", VISIT, 36, version=u, section=k) for k in P]; d.sync(); fix = lambda m, text, why: (d.add("amend", PID, m, document=docs()[-1]["doc_id"], text=text, why=why), d.sync()); w = lambda: kept("note-version", u)
    fix(40, first["text"].replace("Left heel", "RIGHT heel"), "Wrong side"); fix(41, first["text"].replace("Left heel wound is 3 cm", "RIGHT heel wound is 4 cm"), "Measured again"); assert w()["chart_state"] == "waiting" and w()["proof_of_arrival"]["there"][sec]["words"] == P[sec] and sec not in w()["proof_of_arrival"]["placed"]
    fix(42, "\n".join(l for l in first["text"].split("\n") if HEEL not in l), "That was another patient"); assert w()["chart_state"] == "waiting" and w()["proof_of_arrival"]["there"][sec]["words"] == P[sec]; d.add("placed", VISIT, 50, version=u, section=sec, out=True); d.sync(); assert w()["chart_state"] == "arrived" and sec not in w()["proof_of_arrival"]["there"]
def test_signed_papers_go_by_what_each_one_replaces():
    row = lambda key, replaces, at: dict(key=key, body=dict(replaces=replaces, signed_time=at)); a, b, c = row("N1", None, "2026-05-05T08:20"), row("N1-Cz", "N1", "2026-05-05T08:20"), row("N1-Ca", "N1-Cz", "2026-05-05T08:05")          # the last one came from a tablet whose clock is behind
    for rows in ([a, b, c], [c, b, a], [b, a, c]): assert [r["key"] for r in field.in_order(rows)] == ["N1", "N1-Cz", "N1-Ca"]
def test_two_corrections_in_the_same_minute_stand_in_the_order_they_were_made(phone_):
    d = phone_; signs(d); first = docs()[-1]; a = d.add("amend", PID, 45, uid="fix-zzzzzzz", document=first["doc_id"], text=first["text"].replace("Left heel", "RIGHT heel"), why="Wrong side"); d.sync(); one_ = d.last[a]["document"]          # the second one's number comes before the first one's
    b = d.add("amend", PID, 45, uid="fix-aaaaaaa", document=one_, text=first["text"].replace("Left heel wound is 3 cm", "RIGHT heel wound is 4 cm"), why="Measured again"); d.sync(); v = d.refresh().v[VISIT]["corrected"]; assert v["doc"] == d.last[b]["document"] and v["why"] == "Measured again" and "4 cm" in v["text"]; t = " ".join(re.sub("<[^>]+>", " ", nurse().get(f"/notes/{first['doc_id']}/amendments/new").get_data(as_text=True)).split()); assert "RIGHT heel wound is 4 cm" in t, t[:900]
def test_words_typed_above_every_part_belong_to_the_first_part_at_the_office_too(phone_):
    d = phone_; _, (u, _), _ = signs(d); first = docs()[-1]; P = [*parts_of(first["text"])]; assert P[0] != "narrative"; [d.add("placed", VISIT, 36, version=u, section=k) for k in P]; d.sync(); d.add("amend", PID, 40, document=first["doc_id"], text="It was the RIGHT heel and not the left.\n" + first["text"], why="Wrong side"); d.sync()
    w = kept("note-version", u); assert w["chart_state"] == "waiting" and set(P) - {k for k, x in w["proof_of_arrival"]["placed"].items() if x} == {P[0]}; d.add("placed", VISIT, 45, version=u, section=P[0]); d.sync(); assert kept("note-version", u)["chart_state"] == "arrived"
def test_an_aide_marks_her_tasks_and_corrects_her_own_note(office, tmp_path):
    x = go(office, tmp_path, "aide"); assert x["lines"] == [[["interventions", f"{t}: done"] for t in TASKS], 0] and x["state"] == "arrived" and x["was"].startswith("Interventions: Toileting: done.") and "To place Toileting: not done, she had gone already." in x["place"] and "The chart still says Toileting: done." in x["place"] and x["then"] == "arrived"
    assert x["docs"][-1][1] == x["docs"][-2][0] and "not done, she had gone already" in x["docs"][-1][2] and "Toileting: done" in x["docs"][-2][2]

# ---- Somebody else has it
def test_who_already_said_no_is_asked_last_and_a_time_thats_gone_isnt_sent(office, tmp_path):
    x = go(office, tmp_path, "whosaidno"); assert "7:10 AM has passed already" in x["passed"][0] and x["passed"][1] == "" and "That's passed, so this one goes without a time" in x["first"] and "Orville Pebblebrook, PT · said they can't" in x["second"].split("“Please check her heel on Thursday”")[1].strip()[-60:]
    a, b = x["sent"][:2]; assert a["about"]["due_at"] == "2026-05-05T09:00" and not b["about"].get("due") and not b["about"].get("due_at") and b["about"]["again"] == a["message_id"]
def test_an_answer_in_two_lines_is_hers_and_the_worry_stays_open(office, tmp_path):
    x = go(office, tmp_path, "answered"); assert "still on the list" in x["toast"] and "Raised since you were last here The calf is swollen" in x["prep"] and "Answered" not in x["prep"]; n = x["work"][0]["notes"]; assert [y["words"] for y in n] == ["It looks fine to me. No heat, no swelling.", "Hot and 4 cm bigger", "No scan yet"] and not x["work"][0]["closed_at"]

# ---- Which number is right
def test_a_number_she_said_was_wrong_stays_out_and_a_new_one_is_asked_about(office, tmp_path):
    x = go(office, tmp_path, "threetimes"); bp = lambda *n: [f"Blood pressure {y}" for y in n]; assert x["one"] == bp("124/80") and "Both 124/80 and 168/96 were given for blood pressure" in x["asks"] and "142/80" not in x["asks"] and x["both"][0] == bp("124/80", "168/96") and "Which one is right" not in x["both"][1]
    assert "130/80, 124/80 and 168/96 were all given for blood pressure" in x["back"] and "142/80" not in x["back"] and x["all"] == bp("130/80", "124/80", "168/96")          # she put it back, so she says about that one too
    assert "Both 144/82 and 136/82 were given for blood pressure, sitting" in x["ways"] and "Both 120/70 and 118/70 were given for blood pressure, standing" in x["ways"] and "sitting." not in x["sat"].split("Which one is right?")[1] and "Both 120/70 and 118/70" in x["sat"]
    assert [l for l in x["stood"] if "ing" in l] == ["Blood pressure 144/82 sitting", "Blood pressure 118/70 standing"] and {"Oxygen 91%", "No cough"} <= set(x["beside"]) and x["words"] == "oxygen 91%, no cough."
def test_a_reading_taken_again_is_asked_about_on_her_phone_and_at_her_desk(office, tmp_path):
    x = go(office, tmp_path, "sixagain"); assert x["one"] == ["Pain 3 out of 10"] and x["phone"] == x["desk"] == x["then"] == [["pain", ["3", "6"]]] and "two numbers for pain" in x["after"][0] and x["after"][1].startswith("#SECT/") and x["said"] == "Readings saved."
def test_a_tick_on_an_old_page_is_about_the_words_on_that_page(office, tmp_path):
    x = go(office, tmp_path, "oldpage"); left, right = "Left heel wound is 3 cm", "RIGHT heel wound is 3 cm"; assert left in x["on"] and right in x["desk"] and f"The chart still says {left}." in x["desk"] and "Not in the chart yet" in x["desk"] and f"To place {right}." in x["phone"] and f"The chart still says {left}." in x["phone"]
    u = next(r["version"] for r in reversed(docs()) if r.get("version")); d = Device(nurse()); d.add("placed", VISIT, 40, version=u, over=docs()[-1]["doc_id"], section="skin", words="Left heel wound is 3 cm."); d.sync(); w = kept("note-version", u); assert w["proof_of_arrival"]["there"]["skin"]["words"].startswith(left) and not (w["proof_of_arrival"]["placed"] or {}).get("skin")          # and the office goes by the words, whatever paper they're said to be from
def test_an_answer_on_an_old_page_isnt_about_what_came_in_since(office, tmp_path):
    x = go(office, tmp_path, "oldquestion"); assert "Both 142/80 and 124/80 were given" in x["on"] and "168/96" not in x["on"] and x["said"].startswith("The note says 124/80.") and "Both 124/80 and 168/96 were given" in x["then"] and x["both"] == "They're all in the note." and x["lines"] == ["Blood pressure 124/80", "Blood pressure 168/96"]
def test_a_note_left_as_it_was_stays_that_way(office, tmp_path):
    x = go(office, tmp_path, "leftalone"); assert x["open"] == ["open", True] and x["left"] == x["again"] == ["", False]
def test_an_answer_under_the_old_code_isnt_about_the_new_note(office, tmp_path):
    x = go(office, tmp_path, "oldpick"); assert "168/96" in x["page"] and "124/80" in x["page"] and "Which one is right?" in x["page"]
def test_each_time_has_its_own_boxes(office, tmp_path):
    x = go(office, tmp_path, "othertime"); assert "Change the time you left" in x["left"][0] and x["left"][1] == ["", ""] and "Change the arrival time" in x["arrival"][0] and x["arrival"][1] == ["07:10", "I picked the wrong hour"] and [(y["what"], y["now"][11:16], y["why"]) for y in x["row"]["times_changed"]] == [("left", "08:15", "It was a quarter past")]
def test_the_one_she_picked_is_gone_so_the_wrong_one_doesnt_slip_back_in():
    from faith import adapt
    v = dict(type="NURSE", discipline="SN", sections=["vital_signs"]); e = [dict(n=1, text="BP 142/80"), dict(n=2, text="BP 124/80")]; pick = {"blood pressure|": "124/80", "blood pressure| as of": [1, 2]}; n = adapt.draft(e, dict(picked=pick, struck=[2]), v); assert not n["lines"] and [u["text"] for u in n["unsorted"]] == ["BP 142/80"]
    n = adapt.draft(e, dict(picked=pick, struck=[2], placed={"1:0": "vital_signs"}), v); assert [l["text"] for l in n["lines"]] == ["BP 142/80"]          # she says it goes in, and then it does
    r = lambda t: [(w, y) for _, w, y in adapt.readings(t)]; assert r("BP 142/80 sitting and BP 120/70 standing") == r("BP 142/80 sitting, BP 120/70 standing") == r("Sitting BP 142/80, standing BP 120/70") == [("sitting", "142/80"), ("standing", "120/70")] and r("BP 142/80, standing BP 120/70") == [("", "142/80"), ("standing", "120/70")]
