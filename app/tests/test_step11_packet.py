"""HH-727: a made-up referral arrives on paper, and that patient is worked by hand from the fax to 31 days after discharge.

Every step here is something a person does on a screen or a phone. The database is only read, to check what the screens left behind.
The story is the one in data/practice-referral/GUIDE.md, which whoever wrote this code had read, so it proves the steps join up. It isn't a blind test."""
import html, re
import pytest
from conftest import A, Person
from device import Device
from faith import adapt, db, settings, store
import test_step3_desk as D

PID, RID, NURSE, THERAPIST, ASSISTANT = "MU-1001", "RFL-MU-1001", "EMP-001", "EMP-033", "EMP-040"
CODER = "EMP-126"
NIGHT = "EMP-004"          # the nurse who discharges him. Dana Greyling's license ends the same day
OK = "Blood pressure 130/74, pulse 78, breathing 18, temperature 98.0, oxygen 95%"

class Walk:
    """The made-up agency, and whoever is needed next."""
    def __init__(w): w.s = settings.load(A); w.boss = Person(w.s, "cody", w.s["founder_password"]); w.in_ = {}
    def by(w, i):
        if i not in w.in_: w.in_[i] = Person(w.s, w.ask("select login from person where person_id = %s", i)[0]["login"], w.s["staff_password"])
        return w.in_[i]
    def ask(w, q, *v):
        with db.connect(w.s, "owner") as c: return c.execute(q, v).fetchall()
    def at(w, day, time="09:00"): D.clock(w.boss, day, time)
    def rows(w, source): w.boss.get("/more"); return {r["k"]: r["b"] for r in w.ask("select record_key k, body b from record where source = %s and patient_id = %s", source, PID)}
    def made(w, source, who=NURSE): w.by(who).get(f"/patients/{PID}/needs"); return {r["k"]: r["b"] for r in w.ask("select record_key k, body b from worked_out where source = %s and patient_id = %s", source, PID)}
    def needs(w): return {b["what"]: b for b in w.made("need-line").values()}
    def visit(w, day, disc): return next(k for k, b in w.rows("visits").items() if (b["date"], b["discipline"], b["status"]) == (day, disc, "scheduled"))
    def post(w, i, url, says=None, /, **f):
        r = w.by(i).c.post(url, data=dict(f, csrf=w.by(i).csrf)); said = D.said(r) or ""; assert r.status_code in (302, 303) and (says is None or says in said), (url, r.status_code, said); return r
    def text(w, who, url): r = w.by(who).get(url); assert r.status_code == 200, (url, r.status_code); return D.text(r)
    def plan(w, week, disc, day, to, kind=None):
        """The scheduler finds somebody for one ordered visit, offers it, and that person says yes on their phone."""
        h = w.by("EMP-095").text(f"/operations/coverage?for={PID}:{disc}:{week}&day={day}&who={to}" + (f"&type={kind}" if kind else "")); m = re.search(r'<form[^>]*id="offer".*?</form>', h, re.S); assert m, D.text(h)[500:1500]
        f = dict(re.findall(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"', m[0])); [f.pop(x, None) for x in ("csrf", "asked")]; assert f["to"] == to, f
        w.post("EMP-095", "/operations/offers", "Offered to", **dict(f, expires="23:00")); o = w.ask("select record_key k from part where source = 'visit-offer' and patient_id = %s order by part_id desc limit 1", PID)[0]["k"]
        w.post(to, f"/my/offers/{o}/yes", "It's yours")
    def mark(w, url): m = re.search(r'name="seen" value="([^"]+)"', w.by("EMP-122").text(url)); return m[1] if m else "x"
    def press(w, page, step, says=None, /, **f):
        """Presses a button that's really on the page, with what the page put in its form."""
        m = re.search(rf'<form[^>]*action="[^"]*/{step}".*?</form>', w.by("EMP-122").text(page), re.S); assert m, (page, step); had = dict(re.findall(r'<input[^>]*name="([^"]+)"[^>]*type="hidden"[^>]*value="([^"]*)"', m[0]) + re.findall(r'<input[^>]*type="hidden"[^>]*name="([^"]+)"[^>]*value="([^"]*)"', m[0])); had.pop("csrf", None); return w.post("EMP-122", f"{page}/{step}", says, **(had | f))
    def claim(w, key, total, n): w.text("EMP-122", f"/revenue/claims/start/{key}"); return w.post("EMP-122", f"/revenue/claims/start/{key}/make", "Made", total=total, looked="yes", seen=str(n))
    def box(w, who, url, name): return html.unescape(re.search(rf'<textarea[^>]*name="{name}"[^>]*>(.*?)</textarea>', w.by(who).text(url), re.S)[1]).strip()
    def chart(w, day, disc, *lines, score=3, **say):
        """Arrives, writes it down, answers what FAITH asks, reads it over, signs and leaves. The phone sends it all."""
        vid = w.visit(day, disc); d = Device(w.by(w.rows("visits")[vid]["staff_id"])); v = d.v[vid]; d.add("arrive", vid, 0, identified=True); e = d.text(vid, *lines, "Patient signed")
        if it := (v.get("scale") or {}).get("items"): d.add("scores", vid, 25, items={k: score for k in it})
        x = adapt.draft(e, say, v["ask"]); uid, n = d.note(vid, e, not_done={q["section"]: "Nothing to add today" for q in x["questions"] if q["kind"] != "two"}, **say); s = d.sign(vid, uid, n); d.add("leave", vid, 50); d.sync()
        assert not (bad := {k: r for k, r in d.last.items() if r["state"] != "kept"}), bad; return vid

SAW = {}          # what the screens and the record said at each stage of the story, for the tests under it to read

def story(w):
    s = w.s; w.at("2026-06-02", "13:05"); r = D.drop(w.by("EMP-093"), D.practice()); assert r.headers["Location"].endswith(RID), D.said(r)
    w.at("2026-06-02", "14:00"); w.post("EMP-093", f"/operations/referrals/{RID}/accept", "first visit is made", slot=f"{NURSE}|2026-06-03"); e = f"/operations/enrollment/{RID}"; w.post("EMP-093", e, language="English", phone_kind="Mobile"); w.post("EMP-093", e + "/finish"); SAW["list"] = w.rows("medicines")
    w.at("2026-06-03", "08:30"); w.chart("2026-06-03", "SN", "Blood pressure 142/78, pulse 84, breathing 20, temperature 98.1, oxygen 94%. Weight 189", "He doesn't drive now. His daughter took the keys. It takes him two rests and the walker to get to the car", "Lungs have fine crackles at both bases. Two plus swelling in both ankles",
        "Ulcer on the bottom of the right foot, 2.1 by 1.4 by 0.3 cm, a little clear drainage, no smell. Changed the dressing", "Heart failure is the main reason for care. He also has type 2 diabetes with the foot ulcer and takes insulin", "There is an ibuprofen bottle on the counter and he took it Sunday. Told him to stop until the doctor answers. He takes furosemide 40 mg twice a day and glargine 18 units",
        "Taught daily weights and the three warning signs. He could say back one of three", "Plan: nursing 2 times a week for 3 weeks, then once a week for 5 weeks. Physical therapy 2 times a week for 6 weeks")
    w.at("2026-06-03", "17:00"); SAW["unwritten"] = w.needs(); W = f"/patients/{PID}/orders/write"; plan = dict(kind="Plan of care", doctor="DOC-002", taken="2026-06-03", disc=["SN", "SN", "PT"], times=["2", "1", "2"], weeks=["3", "5", "6"], goals="holds his weight within 3 pounds; names all three warning signs; walks 200 feet with the walker", read_back="yes",
        words="Watch his heart failure after a change in his water pill and teach him to weigh himself and know the warning signs. Dress the foot ulcer and judge healing. Physical therapy for walking and the front steps", dx=["Heart failure", "Type 2 diabetes with a foot ulcer", "Long term use of insulin"], code=["I50.9", "E11.621", "Z79.4"])
    w.post(NURSE, W, "runs past the end", **dict(plan, weeks=["3", "9", "6"])); SAW["nothing saved"] = w.rows("orders"); w.post(NURSE, W, "Written, not signed yet", **plan); SAW["plan"] = o = next(iter(w.rows("orders"))); w.post(NURSE, W, "already here", **plan); SAW["written"] = w.needs(); SAW["checks"] = {b["question"]: b for b in w.made("referral-check").values()}
    HOME = f"/patients/{PID}/medications/home"; k = lambda n: f"m:medicines-{PID}-{n}"; w.post(NURSE, HOME, "5 medicines checked", **{k("ibuprofen"): "yes", "f:" + k("ibuprofen")[2:]: "2026-05-10", k("furosemide"): "yes", k("potassium-chloride"): "no", k("insulin-glargine"): "yes", "other": ["melatonin 3 mg at bedtime", ""]}); SAW["home"] = w.rows("medicines"); SAW["apart"] = {b["name"] for b in w.made("medicine-line").values() if b["apart"] and not b["settled"]}
    w.post(NURSE, f"/medicines/medicines-{PID}-ibuprofen/settle", "Say what the patient does now", who="Floyd Thornebury, PA", day="2026-06-03", words="Stop it for good")
    for n, t, what in (("ibuprofen", "Stop it for good. Acetaminophen for the knee.", "stop"), ("furosemide", "Twice a day is right.", "keep"), ("insulin-glargine", "18 units is right.", "keep"), ("potassium-chloride", "Yes, 20 a day. It's at the pharmacy.", "keep"), ("melatonin", "Fine at bedtime.", "keep")): w.post(NURSE, f"/medicines/medicines-{PID}-{n}/settle", "settled", who="Floyd Thornebury, PA", day="2026-06-03", words=t, what=what)
    SAW["settled"] = {b["name"] for b in w.made("medicine-line").values() if b["apart"] and not b["settled"]}
    for what, why in (("Dressings, 2 weeks", "The foot ulcer, every other day"), ("Scale", "Daily weights")): w.post(NURSE, "/operations/supplies/ask", None, patient=PID, item=what, needed_by="2026-06-08", why=why)
    SAW["asked"] = w.needs(); w.at("2026-06-04", "08:15"); w.post("EMP-096", f"/orders/{o}/sent", "Sent to"); [w.post("EMP-089", "/operations/supplies/order", None, key=x, supplier="Marlow Home Supply (made up)", needed_by="2026-06-08") for x in w.rows("supplies")]
    SAW["weeks"] = w.text("EMP-095", f"/patients/{PID}/weeks"); w.plan("2026-06-03", "PT", "2026-06-05", THERAPIST); w.plan("2026-06-03", "PT", "2026-06-08", THERAPIST, "THERAPY"); w.plan("2026-06-03", "SN", "2026-06-08", NURSE); w.plan("2026-06-10", "SN", "2026-06-12", NURSE); w.post("EMP-097", "/operations/coverage-checks/run")
    # Medicare hears that care started. It turns the first one down, and the second one goes on day 6 (HH-115)
    N = dict(kind="notices", id=f"{PID}|2026-06-03"); w.post("EMP-122", "/revenue/medicare/send", None, **N); w.post("EMP-122", "/revenue/medicare/answer", None, **N, reply="no", words="The member number doesn't match"); SAW["sent back"] = w.made("clock")
    w.at("2026-06-05"); w.chart("2026-06-05", "PT", OK, "Walked 25 feet with the walker and then had to sit. He needs a hand to get up from the chair", "He didn't drive. He goes out only to the doctor, and his daughter takes him", "Taught him to stand and rest before he walks. He could show it back", "Plan: therapy 2 times a week for 6 weeks for walking, transfers and the front steps")
    w.at("2026-06-08"); w.post("EMP-122", "/revenue/medicare/send", None, **N); w.post("EMP-122", "/revenue/medicare/answer", None, **N, reply="yes"); SAW["accepted"] = w.made("clock"); w.post(NURSE, "/revenue/medicare/send", None, kind="assessments", id=f"{PID}-V01-A"); w.post(NURSE, "/revenue/medicare/answer", None, kind="assessments", id=f"{PID}-V01-A", reply="yes")
    w.chart("2026-06-08", "SN", "Blood pressure 134/76, pulse 80, breathing 18, temperature 98.0, oxygen 95%. Weight 190", "Lungs clear at the bases. One plus swelling in both ankles", "Ulcer on the bottom of the right foot, 2.0 by 1.3 by 0.3 cm, a little clear drainage, no smell. Changed the dressing", "Taught the three warning signs again. He could say back two of three", "He still can't leave home without help and the walker", "Next visit Friday to check his weight and the foot")
    w.chart("2026-06-08", "PT", OK, "Walked 35 feet with the walker and one rest", "Practiced standing up from the chair 5 times with a hand on his arm", "Will work on the steps next week"); [w.post(NURSE, "/operations/supplies/came", None, key=x, day="2026-06-08", said="I saw it in the home") for x in w.rows("supplies")]
    # Day 10. He's worse, she calls from the home, and the doctor adds one visit
    w.at("2026-06-12"); w.chart("2026-06-12", "SN", "Blood pressure 148/86, pulse 96, breathing 24, temperature 98.2, oxygen 90%. Weight 195", "Fine crackles halfway up both lungs. Three plus swelling to the knees", "He is short of breath lying down and slept in the recliner last night", "Ulcer on the bottom of the right foot, 1.9 by 1.2 by 0.2 cm, scant clear drainage, no smell. Changed the dressing",
        "Called the doctor from the home about the weight and the breathing. He said give one extra furosemide 40 mg today and recheck tomorrow", "Taught him to keep his feet up and call us the same day if his breathing gets worse"); w.at("2026-06-12", "09:55"); before = w.text("EMP-095", f"/patients/{PID}/weeks")
    more = dict(kind="Change of plan", doctor="DOC-002", taken="2026-06-12", words="Weight up 5 pounds. Give one extra furosemide 40 mg today, then recheck tomorrow", read_back="yes"); w.post(NURSE, W, "how many times and by what day", **more, more_disc="SN", more="1", more_by=""); w.post(NURSE, W, "Written, not signed yet", **more, more_disc="SN", more="1", more_by="2026-06-13")
    SAW["before"], SAW["after"] = before, w.text("EMP-095", f"/patients/{PID}/weeks"); SAW["extra"] = next(k for k in w.rows("orders") if k != o); w.plan("2026-06-10", "SN", "2026-06-13", NURSE); w.post("EMP-096", f"/orders/{SAW['extra']}/sent", "Sent to"); SAW["planned"] = w.text("EMP-095", f"/patients/{PID}/weeks")
    w.at("2026-06-13"); w.chart("2026-06-13", "SN", "Blood pressure 136/78, pulse 84, breathing 20, temperature 98.0, oxygen 94%. Weight 192", "A few crackles at the bases. Two plus swelling to the shins", "He took the extra furosemide and slept flat with two pillows. Taught him what to do on a high weight day", "Next visit Tuesday")
    for day in ("2026-06-15", "2026-06-16"): w.plan("2026-06-10", "PT", day, ASSISTANT, "THERAPY")
    w.plan("2026-06-10", "SN", "2026-06-16", NURSE); SAW["assistant"] = {b["visit_type"] for b in w.rows("visits").values() if b.get("staff_id") == ASSISTANT}
    # The weeks after. He gets better, and one therapy visit is never made
    th = lambda ft, more=None: [OK, f"Walked {ft} feet with the walker, one person beside him", *([more] if more else []), "He still needs practice on the front steps. Will work on the steps next visit"]
    sn = lambda kg, ulcer, more: [f"Blood pressure {kg - 60}/74, pulse {kg - 112}, breathing 18, temperature 98.0, oxygen 95%. Weight {kg}", "Lungs clear. One plus swelling in both ankles", f"Ulcer on the bottom of the right foot, {ulcer} cm, scant clear drainage, no smell. Changed the dressing", more, "He still can't leave home without help and the walker", "Will check his weight and the foot next visit"]
    w.at("2026-06-15"); w.chart("2026-06-15", "PT", *th(40)); w.at("2026-06-16"); w.chart("2026-06-16", "PT", *th(45)); w.chart("2026-06-16", "SN", *sn(191, "1.8 by 1.1 by 0.2", "Taught him to read the salt on food labels. He read two cans back to me right")); [w.post("EMP-096", f"/orders/{x}/signed", None, day="2026-06-16", who="Floyd Thornebury, PA") for x in w.rows("orders")]; SAW["signed"] = w.rows("orders")
    # The plan's words for one diagnosis aren't on any provider's page, so a coder finds the hospital's own words before the claim can go
    CODES = f"/patients/{PID}/codes"; SAW["codes"] = {b["code"]: b["state"] for b in w.made("code-line", CODER).values()}; hospital = next(k for k, b in w.rows("documents").items() if b["kind"] == "Hospital discharge summary"); w.post(CODER, CODES + "/found", "That page doesn't say those words", code="E11.621", doc=hospital, words="Type 2 diabetes with a foot ulcer")
    w.post(CODER, CODES + "/found", "Written down, with the page it's on", code="E11.621", doc=hospital, words="Type 2 diabetes with an ulcer on the bottom of the right foot"); SAW["coded"] = {b["code"]: b["state"] for b in w.made("code-line", CODER).values()}
    for wk, disc, day, to, kind in (("06-17", "PT", "06-19", ASSISTANT, "THERAPY"), ("06-17", "SN", "06-19", NURSE, None), ("06-17", "SN", "06-23", NURSE, None), ("06-17", "PT", "06-23", ASSISTANT, "THERAPY"), ("06-24", "PT", "06-24", ASSISTANT, "THERAPY"), ("06-24", "SN", "06-26", NURSE, None), ("06-24", "PT", "06-29", ASSISTANT, "THERAPY"), ("07-01", "PT", "07-01", ASSISTANT, "THERAPY"), ("07-01", "SN", "07-02", NURSE, None), ("07-01", "PT", "07-06", THERAPIST, "REASSESS"), ("07-08", "SN", "07-13", NURSE, None), ("07-08", "PT", "07-08", ASSISTANT, "THERAPY"), ("07-08", "PT", "07-14", THERAPIST, "DISC_DC")): w.plan("2026-" + wk, disc, "2026-" + day, to, kind)
    for day, ft in (("06-19", 60), ("06-23", 80), ("06-24", 100), ("06-29", 120), ("07-01", 130)): w.at("2026-" + day); w.chart("2026-" + day, "PT", *th(ft))
    w.at("2026-06-19", "14:00"); w.chart("2026-06-19", "SN", *sn(189, "1.6 by 1.0 by 0.2", "He named all three warning signs without help")); w.at("2026-06-23", "14:00"); w.chart("2026-06-23", "SN", *sn(188, "1.5 by 0.9 by 0.2", "Went over what to do on a high weight day. He can say it back")); w.at("2026-06-26"); w.chart("2026-06-26", "SN", *sn(187, "1.4 by 0.8 by 0.2", "He weighed himself and wrote it down every day this week"))
    # The first 30 days are billed, on somebody's yes
    first, second = f"{PID}:2026-06-03", f"{PID}:2026-07-03"; w.at("2026-07-02"); SAW["too soon"] = "claim-due" in {b["kind"] for b in w.made("need-line").values()} or bool(w.made("claim-due", "EMP-122")); w.chart("2026-07-02", "SN", *sn(188, "1.1 by 0.7 by 0.1", "He called the office himself about a two pound gain on Tuesday, and it was gone the next day"))
    w.at("2026-07-06"); w.chart("2026-07-06", "PT", OK, "Reassessed him today. Walked 160 feet with the walker by himself, 25 feet on June 5", "Up and down the front steps with a rail and no help", "Plan: one more week of the home exercises, then done"); SAW["due"] = w.made("claim-due", "EMP-122"); SAW["claims"] = []
    w.post("EMP-122", f"/revenue/claims/start/{first}/make", None, total="2450.00", looked="yes", seen="1"); SAW["miscounted"] = w.rows("claims"); n = len(next(iter(SAW["due"].values()))["visit_ids"]); w.claim(first, "2450.00", n); C = f"/revenue/claims/{PID}-C01"
    w.post("EMP-122", C + "/send", "Nobody has said yes", seen=w.mark(C)); w.press(C, "yes", "Authorized", looked="yes"); w.press(C, "send", "Sent"); w.post("EMP-122", C + "/send", "It already went", seen=w.mark(C)); w.press(C, "reply", None, what="file accepted"); w.press(C, "reply", None, what="claim accepted"); SAW["sent"] = w.made("claim-check")[f"{PID}-C01"]
    # The July 8 therapy visit is never made. Nobody wrote why, so it's on the scheduler's list until somebody does
    w.at("2026-07-10"); w.by("EMP-095").get("/operations/schedule"); SAW["no word"] = w.made("visit-gap", "EMP-095")
    SAW["visit unconfirmed"] = w.needs()
    slot = next(iter(SAW["no word"])); w.post("EMP-095", "/operations/gaps/reason", "Say why it wasn't made", slot=slot, why=""); w.post("EMP-095", "/operations/gaps/reason", "Saved with the reason", slot=slot, why="His heart doctor's visit ran over and he was too tired", told="Dr. Thornebury's office, by phone"); SAW["said why"] = w.made("visit-gap", "EMP-095")
    SAW["visit documented"] = w.needs()
    # Care winds down. The notice goes in his hands more than two days ahead
    w.plan("2026-07-15", "SN", "2026-07-21", NIGHT, "DC"); SAW["tell him"] = w.needs(); U = f"/episodes/{PID}-E1"; w.at("2026-07-13"); w.chart("2026-07-13", "SN", *sn(187, "0.4 by 0.3 by 0", "He could say back all three warning signs and when to call"))
    w.post(NURSE, U + "/notice", "Write who signed", ends="2026-07-21", day="2026-07-13", how="refused", words=""); w.post(NURSE, U + "/notice", "8 days before care ends", ends="2026-07-21", day="2026-07-13", how="signed"); w.post(NURSE, U + "/notice", "already on file", ends="2026-07-21", day="2026-07-13", how="signed"); SAW["told"] = w.needs()
    w.at("2026-07-14"); w.chart("2026-07-14", "PT", OK, "Walked 200 feet with the walker by himself", "Up and down the front steps with a rail and no help", "Therapy goals met. Discharged from therapy today", score=5)
    w.at("2026-07-21"); w.chart("2026-07-21", "SN", "Blood pressure 124/70, pulse 74, breathing 16, temperature 98.0, oxygen 96%. Weight 186", "Lungs clear. No swelling in either ankle", "The ulcer on the bottom of the right foot is closed. No drainage", "Walked 200 feet with the walker by himself", "He could say back all three warning signs and when to call", "Goals reviewed one by one with him and his daughter, and all three are met", "Discharged today. He and his daughter have the medicine list, and he sees the doctor on July 28", score=5)
    w.at("2026-07-21", "13:00"); SAW["left"] = w.needs()
    home = dict(watch="Weight up 3 pounds in a day or 5 in a week, more swelling, or trouble breathing lying down", call="The agency, day or night. 911 for chest pain or trouble breathing", doctor="DOC-002", visit="2026-07-28", day="2026-07-21"); SAW["list to take home"] = w.box(NIGHT, U + "/transition", "meds")
    w.post(NIGHT, U + "/instructions", "The doctor stopped ibuprofen on Jun 3", **home, meds=SAW["list to take home"] + "\nIbuprofen 600 mg as needed"); w.post(NIGHT, U + "/instructions", "On file with your name on it", **home, meds=SAW["list to take home"]); SAW["instructions"] = next(b["text"] for b in w.rows("documents").values() if b["kind"] == "Patient instructions")
    SAW["summary"] = w.box(NIGHT, U + "/transition", "words"); w.post(NIGHT, U + "/summary", "Signed", words=SAW["summary"]); a = f"{next(k for k, b in w.rows('visits').items() if b['visit_type'] == 'DC')}-A"; w.post(NIGHT, "/revenue/medicare/send", "Sent", kind="assessments", id=a); w.post(NIGHT, "/revenue/medicare/answer", None, kind="assessments", id=a, reply="yes"); SAW["day 49"] = w.text("EMP-091", U + "/transition")
    w.at("2026-07-23"); w.post(NIGHT, U + "/call", "on file", day="2026-07-23", words="He weighs himself every morning, 186 today. No swelling", **{"with": "His daughter"}); SAW["overview"] = w.text("EMP-091", f"/patients/{PID}")
    # The first claim is paid. The second is turned down, and the record answers it
    w.press(C, "paid", "is written down", amount="2450.00", day="2026-07-20"); w.claim(second, "1400.00", len(w.made("claim-due", "EMP-122")[second]["visit_ids"])); C2 = f"/revenue/claims/{PID}-C02"; w.press(C2, "yes", "Authorized", looked="yes"); w.press(C2, "send", "Sent"); w.press(C2, "reply", None, what="file accepted"); w.press(C2, "reply", None, what="claim accepted")
    w.at("2026-08-06"); w.press(C2, "denied", "Pick the payer's reason", day="2026-08-05", reason="", words="", due="2026-12-03"); r = w.press(C2, "denied", "Written down", day="2026-08-05", reason="No timely face-to-face visit in the record", words="", due="2026-12-03"); L = r.headers["Location"]; SAW["denial"] = w.made("denial-line", "EMP-122"); SAW["letter"] = w.text("EMP-122", L)
    w.press(L, "yes", "Check the box"); w.press(L, "yes", "Yes is written down", looked="yes"); w.press(L, "file", "Filed"); w.at("2026-08-19"); w.press(L, "answer", "Written down", answer="Paid on appeal"); w.press(C2, "paid", "is written down", amount="1400.00", day="2026-08-19")
    w.post("EMP-091", U + "/lesson", "nowhere until somebody approves", words="Put the scale and the weight log in his hands at the first visit", to=NIGHT); w.post("EMP-091", f"{U}/lesson/{next(iter(w.rows('lesson')))}", "Approved", said="approved")
    w.at("2026-08-21"); w.post("EMP-091", U + "/day31", "Nobody can know before it passes", home="yes", how="His daughter, on the phone"); w.at("2026-08-22"); w.post("EMP-091", U + "/close", "still home on day 31"); w.post(NIGHT, U + "/day31", "Saved", home="yes", how="His daughter, on the phone"); w.post("EMP-091", U + "/close", "Closed"); SAW["end"] = w.needs(); SAW["closed"] = w.text("EMP-091", U + "/transition")

@pytest.fixture(scope="module")
def walk(): w = Walk(); story(w); return w
def test_HH_727_a_packet_becomes_a_patient_and_nothing_saves_that_the_rules_refuse(walk):
    assert {b["name"] for b in SAW["list"].values()} == {"furosemide", "carvedilol", "lisinopril", "potassium chloride", "insulin glargine", "metformin", "atorvastatin", "ibuprofen"} and "Finish the note from Jun 3" not in SAW["unwritten"] and not SAW["nothing saved"]; plan = SAW["signed"][SAW["plan"]]; assert plan["signed"] == "2026-06-16" and plan["signed_by"] and any("plan of care" in x.lower() for x in SAW["unwritten"]) and not any(x.startswith("Write the plan of care") for x in SAW["written"])
    assert SAW["apart"] == {"ibuprofen", "furosemide", "insulin glargine", "potassium chloride", "melatonin"} and not SAW["settled"]
    want = {"Dressings, 2 weeks", "Scale"}; assert {b["item"] for b in walk.rows("supplies").values()} == want and all(b["arrived"] == "2026-06-08" for b in walk.rows("supplies").values())
def test_HH_115_the_first_notice_is_turned_down_and_the_second_is_accepted_on_day_6(walk):
    one = lambda l: next(b for k, b in l.items() if ":notice-of-admission:" in k); a, b = one(SAW["sent back"]), one(SAW["accepted"]); assert a["due"][:10] == "2026-06-08" and a["state"] in ("open", "due soon") and b["state"] == "done on time" and b["done_at"][:10] == "2026-06-08"
def test_a_worse_day_brings_one_extra_visit_with_a_day_on_it(walk):
    assert "Jun 13" in SAW["after"] and "Jun 13" not in SAW["before"]; x = SAW["signed"][SAW["extra"]]; assert x["kind"] == "Change of plan" and "furosemide" in x["text"]; v = [b for b in walk.rows("visits").values() if b["date"] == "2026-06-13"]; assert [b["status"] for b in v] == ["done"]
def test_every_visit_ordered_was_made_or_says_why_it_was_not(walk):
    assert [(b["kind"], b["date"]) for b in SAW["no word"].values()] == [("no word", "2026-07-08")] and not SAW["said why"]
    v = walk.rows("visits").values(); n = lambda d, s: sum(b["discipline"] == d and b["status"] == s for b in v); assert (n("SN", "done"), n("PT", "done"), n("PT", "missed")) == (11, 11, 1) and not [b for b in v if b["status"] == "scheduled" and b["date"] <= "2026-07-21"]
    notes = {b["visit_id"] for b in walk.rows("documents").values() if b.get("visit_id") and b.get("signed_at")}; assert {b["visit_id"] for b in v if b["status"] == "done"} <= notes; assert SAW["assistant"] == {"ASSIST"}          # the same ordered visit, under the name it has when an assistant makes it

def test_a_gap_asks_for_verification_before_its_recorded_as_missed(walk):
    waiting = SAW["visit unconfirmed"]["Check whether the visit occurred"]
    assert waiting["state"] == "overdue"
    assert "No visit note" in waiting["whats_in_the_way"]
    assert "completed visit note" in waiting["closed_by"]["needs"]
    after = SAW["visit documented"]
    assert "Check whether the visit occurred" not in after
    assert after["Missed visit documented"]["state"] == "done"
def test_a_claim_waits_for_its_30_days_a_count_that_is_right_and_a_yes(walk):
    assert not SAW["too soon"] and not SAW["miscounted"] and SAW["sent"]["stage"] == "accepted" and SAW["sent"]["yes"]["name"] == "Ursula Larkspurry"; l = walk.rows("claims"); assert {k: b["paid_cents"] for k, b in l.items()} == {f"{PID}-C01": 245000, f"{PID}-C02": 140000}; ids = [i for b in l.values() for i in b["visit_ids"]]
    done = {k for k, b in walk.rows("visits").items() if b["status"] == "done"}; assert len(ids) == len(set(ids)) and set(ids) == done          # every visit made is on one claim, and nothing else is
def test_a_diagnosis_goes_on_the_claim_only_in_a_providers_own_words(walk):
    assert SAW["codes"]["E11.621"] == "none" and SAW["coded"]["E11.621"] == "a coder found the words" and "none" not in SAW["coded"].values(), (SAW["codes"], SAW["coded"])
def test_the_denial_comes_with_its_proof_and_the_letter_has_no_side_notes(walk):
    b = next(iter(SAW["denial"].values())); assert b["right"] == "no" and "it was Jun 1" in b["proof"][0]["what"]; t = SAW["letter"]; assert "The payer was wrong" in t and "separate check" not in t[t.index("We're appealing"):t.index("Please review")]; assert next(iter(walk.made("denial-line", "EMP-122").values()))["state"] == "won"
def test_a_medicine_the_doctor_stopped_never_goes_home_on_a_list(walk):
    took = SAW["list to take home"].lower(); assert "ibuprofen" not in took and all(x in took for x in ("furosemide 40 mg twice a day", "insulin glargine 18 units", "melatonin 3 mg", "potassium chloride 20 meq")); assert "buprofen" not in SAW["instructions"]
    now, _, stopped = SAW["summary"].partition("Stopped during this care: "); assert "buprofen" not in now and stopped.startswith("ibuprofen on Jun 3")
def test_the_notice_that_care_is_ending_is_asked_for_and_leaves_when_it_is_on_file(walk):
    x = SAW["tell him"]["Give the notice that care is ending"]; assert x["by_when"]["at"][:10] == "2026-07-19" and x["state"] == "open"; assert "Give the notice that care is ending" not in SAW["told"]
def test_his_page_stays_open_until_the_31st_day_and_closes_with_nothing_left(walk):
    assert "7 / 7" in SAW["day 49"] and "What keeps this page open" in SAW["day 49"] and "Nothing. The 31 days have passed" in SAW["closed"] and "Orville Pebblebrook closed it" in SAW["closed"]; assert not [k for k, b in SAW["end"].items() if b["state"] != "done"], {k: b["state"] for k, b in SAW["end"].items()}
    assert "Discharged" in SAW["overview"] and "On service" not in SAW["overview"] and not walk.made("trouble")
def test_every_page_about_him_opens_for_everyone_who_may_see_it(walk):
    """Each person starts at the pages about him and follows every link that names him."""
    first = [f"/patients/{PID}", f"/patients/{PID}/needs", f"/episodes/{PID}-E1/transition", f"/revenue/claims/{PID}-C01", f"/revenue/claims/{PID}-C02", f"/patients/{PID}/weeks", f"/patients/{PID}/medications/reconcile", f"/revenue/medicare?for={PID}", f"/patients/{PID}?tab=records"]; broken, n = [], 0
    for i in (NIGHT, "EMP-091", "EMP-122", THERAPIST, "EMP-095", "EMP-126", "EMP-080"):
        seen, ahead, kinds = set(), list(first), {}
        while ahead:
            u = ahead.pop(0).split("#")[0]; kind = re.sub(r"=[^&]*|[0-9a-f]{8,}|\d+", "", u)
            if u in seen or kinds.get(kind, 0) >= 3: continue          # three of a kind is enough
            seen.add(u); kinds[kind] = kinds.get(kind, 0) + 1; r = walk.by(i).get(u); n += 1
            if r.status_code >= 500 or r.status_code == 404 and u not in first: broken.append((i, u, r.status_code))
            if r.status_code == 200 and "text/html" in r.headers.get("Content-Type", ""): ahead += [h for x in re.findall(r'href="(/[^"]*)"', r.get_data(as_text=True)) if PID in (h := html.unescape(x))]
    assert not broken and n > 200, (n, broken[:10])
