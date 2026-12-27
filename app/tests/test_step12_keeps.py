"""HH-642, HH-718. What a clinician writes on a phone is never lost, and never shows as saved when it isn't.

A third reviewer lost words eight ways: a signal that dropped half way through an answer, a full phone, a browser that cleaned house, two tabs, two people on one phone, and a trial cleared while a note was still waiting. Each is here, done to a real browser. The browser's side is states/trial_phone.cjs."""
import re
import pytest
from faith import db, settings
from test_step12_phone import FIRST, NOTE, RUTH, after, at_work, clear, office, phone, sent, trial

def test_what_never_reached_the_office_is_said_before_its_erased(office, tmp_path):
    login = trial(FIRST); office.up(FIRST); x = phone(tmp_path, office, "unsent", dict(clear=lambda: clear(office, FIRST)), trial=login)
    assert "Dana Greyling" in x["asks"] and "1 thing" in x["asks"] and NOTE not in x["asks"] and not RUTH.search(x["asks"]) and len(x["kept"]["drawers"]) == 1
    assert NOTE in x["reads"] and "Ruth Ellingsworth" in x["reads"] and "gone" in x["ends"] and x["gone"] == dict(drawers=[], whose=None, owners=[]) and "Nora Ashbridge" in x["next"] and sent(FIRST) == []

def test_an_answer_that_was_cut_off_is_no_answer(office, tmp_path):
    login = trial(FIRST); office.up(FIRST); x = phone(tmp_path, office, "cut", {}, trial=login)
    assert x["cuts"] >= 3 and x["pack"]["visits"] == x["me"]["visits"] == x["day"] and x["day"] and x["pack"]["link"] == x["me"]["link"] == "offline" and "Welcome back" in x["opens"] and "This is for visits" not in x["opens"] and x["box"] == x["still"] == "Half typed: she fell on Tuesday"

def test_a_full_phone_never_says_saved(office, tmp_path):
    login = trial(FIRST); office.up(FIRST); x = phone(tmp_path, office, "full", {}, trial=login)
    assert "out of room" in x["told"] and "No room" in x["page"] and "In the note" not in x["page"] and x["box"] == x["after_lock"] == NOTE and x["waits"] == []
    assert "In the note" in x["saved"] and "No room" not in x["saved"] and x["two"] == [NOTE, "Water pill not taken since Friday."] and x["sent"]["link"] == "online" and x["left"] == [] and sent(FIRST) == x["two"] and x["out"]

def test_two_tabs_cant_write_over_each_other(office, tmp_path):
    login = trial(FIRST); office.up(FIRST); x = phone(tmp_path, office, "twins", {}, trial=login)
    assert "Put your code in to carry on in this one" in x["first"] and NOTE not in x["first"] and NOTE[:30] in x["second"] and x["box"] == "and she says it hur" and x["wrote"] == [NOTE, "Water pill not taken since Friday."]
    assert NOTE[:30] in x["shows"] and "Water pill" in x["shows"] and x["left"] == [] and sent(FIRST) == x["wrote"] and x["versions"][-1] == 2

def test_one_persons_patients_never_land_in_anothers_drawer(office, tmp_path):
    login = trial(FIRST); s = settings.load(FIRST)
    with db.connect(s, "owner") as c: o = c.execute("select login, name, person_id from person where active and login is not null and role in ('LPN', 'PT', 'OT', 'HHA', 'MSW', 'SLP', 'PTA') order by person_id limit 1").fetchone(); me = c.execute("select name from person where person_id = 'EMP-001'").fetchone()["name"]
    office.up(FIRST); x = phone(tmp_path, office, "stranger", {}, trial=login, other=[o["login"], s["staff_password"]], names=[me, o["name"]])
    assert me in x["first"] and o["name"] in x["then"] and x["kept"]["drawers"] == [] and x["pull"][0] == x["pull"][2] == x["pull"][3] == o["person_id"] and "Somebody else" in x["pull"][1]

def test_a_browser_that_throws_everything_out_loses_nothing_on_the_screen(office, tmp_path):
    login = trial(FIRST); office.up(FIRST); x = phone(tmp_path, office, "thrown", {}, trial=login)
    assert x["slept"] == ["She slept two hours"] and "nowhere else until it's sent" in x["told"] and x["box"] == NOTE and "In the note" in x["page"] and "Keep open" in x["page"] and x["sent"]["link"] == "online" and x["left"] == [] and sent(FIRST) == ["She slept two hours", NOTE]
