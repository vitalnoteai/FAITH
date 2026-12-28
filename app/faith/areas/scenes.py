"""The staged scenes (specs/25), beside the practice page. Cody starts one on purpose, watches what FAITH does, and ends it. scenes.py does the staging.

Nothing here is a sample. What a scene did is read back from the record each time the page opens, so a number changes when the record does."""
from flask import g
from .. import leave, line, outage, people, scenes, store
from ..ui import desk as d
from ..ui.html import el, j
from ..words import VISIT
from .downtime import clock, stamp
from .growth import new
from .needs import many

HERE = "/practice/scenes"
# key, requirement, what it's called, what happens when it starts, what to look for, what proves it
ALL = [
    ("chart", "HH-691", "The chart goes down at 7 for a day", "The clock goes to the morning in the made-up vendor's own notice, and the chart stops answering. You look around, finish the day, and let it answer.",
        ["Today's visits, addresses, allergies and high-risk medicines still show, each with how old it is.", "No list says it's empty. Each one says when the chart last answered.", "A nurse's phone holds the same day.", "When the chart is back, each visit written here sits beside the chart's. A person settles what doesn't match, and nothing is there twice."],
        ["test_step11_scenes.py: test_HH_691_the_chart_goes_down_at_seven_and_every_clinician_finishes_the_day", "test_step5_screens.py: test_a_cut_chart_never_looks_like_an_empty_list"]),
    ("leaving", "HH-692", "An agency leaves and wants everything back", "This one has its own page, because its last step destroys a copy for good. You make the export here, and nothing is destroyed until the administrator has opened it and you've answered twice.",
        ["A file for every kind of record, each with a count and a checksum.", "Nobody can change a record while the export waits.", "The copy can't be destroyed before somebody at the agency says the export opens."],
        ["test_step11_leaving.py: test_it_loads_into_an_empty_database_with_one_command_and_everything_matches", "test_step11_leaving.py: test_then_its_gone_nothing_opens_and_theres_a_dated_proof"]),
    ("drafter", "HH-650", "The drafter stops in the middle of a visit", f"FAITH has no AI drafter yet, so a stand-in plays it: plain code that drops a few small words. {scenes.VISITS} made-up visits get under way with it on, and it stops before any of them is finished.",
        ["All of them finish and get signed.", "Previously shortened entries stay in the draft.", "Every part of a note that's still missing is asked for, the same as before.", "The phones say drafting is off."],
        ["test_step11_scenes.py: test_HH_650_the_drafter_stops_in_the_middle_of_twenty_visits", "test_step4_field.py: test_a_model_can_shorten_and_never_add"]),
    ("two", "HH-643", "One visit, written on two devices with no signal", "A nurse writes the same visit on a phone and on a tablet. Then both get a signal.",
        ["Both are kept, side by side, and neither is on top.", "The visit is held off the claim, and it can't be signed.", "Their manager can't pick. Only the nurse can."],
        ["test_step4_app.py: test_two_devices_with_no_signal_and_the_clinician_picks", "test_step4_field.py: test_the_same_visit_on_two_devices_keeps_both_and_only_its_clinician_picks"]),
    ("day", "HH-642", "A whole day with no signal", "The busiest clinician in the West makes every visit with no signal. That evening the phone sends all of it, and then sends the same pile again, the way it does when the first answer never got back.",
        ["Every visit, entry and signature is there.", "The second time, each one is already here and nothing is written.", "Each time on a note is the time in the home, not the time it was sent."],
        ["test_step4_app.py: test_a_whole_day_in_the_west_with_no_signal_and_two_dead_batteries", "test_step4_field.py: test_everything_sent_twice_lands_once"]),
    ("route", "HH-637", "The way into the chart fails halfway through 50 notes", f"{scenes.NOTES} signed notes go to the made-up chart by its approved connection. After the twenty-fifth it stops taking them. Then you open it again and send all fifty again.",
        ["Every note that didn't get there says stuck, and why.", "None of them is lost, and none says it arrived when it didn't.", "After all fifty go again, the chart has one copy of each."],
        ["test_step4_field.py: test_two_hundred_notes_by_an_approved_connection", "test_step11_scenes.py: test_HH_637_the_way_in_fails_halfway_through_fifty_notes"]),
    ("money", "HH-719", "AI use passes $75, and then $90", "Made-up AI calls, one after another, until FAITH refuses one. No AI is called and nothing is spent. They're counted apart, so your real month doesn't change.",
        ["You're told once, at the call that reaches the first number.", "The call that would pass the second one is never made.", "Notes and checks go on without it."],
        ["test_step1.py: test_ai_tells_then_stops_at_the_right_call", "test_step1.py: test_ai_limit_holds_when_calls_come_at_once"]),
    ("office", "HH-705", "One office tries to open another office's patients", "Two made-up offices each get a sign-in. One of them asks for the other's patients every way it can, straight from the database with no page in the way.",
        ["It gets every patient it sent.", "It gets none of the other office's, any way it asks.", "You can sign in as that office yourself and look."],
        ["test_step9_office.py: test_HH_705_an_office_sees_every_patient_it_sent_and_none_of_another_offices", "test_step9_growth.py: test_HH_705_one_request_and_the_same_count_a_month_later"])]
NAME = {x[0]: x[2] for x in ALL}
READ = {"arrived": ("In the chart", "mint"), "stuck": ("Stuck", "red"), "waiting": ("Waiting", "warn"), "sent": ("Sent", "cyan"), "draft": ("Draft", "")}

def routes(app, k):
    boss = lambda: g.me["real_role"] == "Founder"
    be = lambda who, name, there="", say=None: d.do(say or f"Work as {name}", "/be", person=who, there=there)
    def notes(c, keys): return {r["k"]: r["body"] for r in c.execute("select record_key k, body from record where source = 'note-version' and record_key = any(%s)", (list(keys),))}
    def who(c, pids): return people.names_of(c, list(pids))
    def visit_of(c, vids): return {r["k"]: r for r in c.execute("select record_key k, patient_id pid, body from record where source = 'visits' and record_key = any(%s)", (list(vids),))}
    at = lambda t: stamp(t) if t else "Not yet"

    # Each of these reads one scene back: (numbers, the rows behind them, more to say, where to look)
    def chart(c, x):
        off, o = outage.down(c), outage.last(c); m = (o or {}).get("matched") or {}
        stats = [("The chart", "Down" if off else "Answering", f"The vendor's notice says {' to '.join(clock(x['day'] + 'T' + x[h]) for h in ('down', 'back'))}", "red" if off else "mint")] + ([("Written here while it was down", len(x["visits"]), "Visits made and signed", "cyan"), ("The same in both", m.get("same", 0), "Nothing to do", "mint"), ("Only written here", m.get("alone", 0), "The chart had nothing"), ("To settle", m.get("open", 0), "They don't agree", "warn" if m.get("open") else "mint")] if x.get("visits") is not None else [])
        name = k.names(c).get(x["nurse"], "a nurse"); more = d.txt("Two of the eight were written seven minutes later than the chart says, on purpose. Those are the ones to settle.") if x.get("visits") else ""; return stats, "", more, [d.btn("When the chart is down", k.url("DWN")), d.btn("Schedule", k.url("OP05")), be(x["nurse"], name, "phone", f"Open {name}'s phone") if x.get("nurse") and off else ""]
    def drafter(c, x):
        got = notes(c, [v["version"] for v in x["visits"]]); vs = visit_of(c, [v["visit"] for v in x["visits"]]); names, folk = k.names(c), who(c, [r["pid"] for r in vs.values()]); signed = [v for v in x["visits"] if (got.get(v["version"]) or {}).get("signed_by")]; asked = [v for v in x["visits"] if v["asked"] and v["same"]]
        stats = [("Visits under way when it stopped", len(x["visits"]), "Each had its first two entries"), ("Finished and signed", len(signed), "After it stopped", "mint" if len(signed) == len(x["visits"]) else "red"), ("Shortened note entries", sum(v["short"] for v in x["visits"]), f"{sum(v['stays'] for v in x['visits'])} still that way in the signed note"), ("Still asked for what was missing", len(asked), f"Of {len(x['visits'])}, after it stopped", "mint" if len(asked) == len(x["visits"]) else "red")]
        rows = [[d.sub(folk.get(vs[v["visit"]]["pid"], v["visit"]) if v["visit"] in vs else v["visit"], names.get(v["staff"], v["staff"])), v["short"], v["stays"], many(v["asked"], "thing"), d.tag("Signed", "mint") if (got.get(v["version"]) or {}).get("signed_by") else d.tag(v["refused"] or "Not signed", "red")] for v in x["visits"]]
        a = x["visits"][0]; return stats, d.flush("The visits", d.table(["Visit", "Shortened before it stopped", "Still shortened", "Asked for after it stopped", "Where it stands"], rows, stacks=True)), d.rows([("What the phones said before", x["before"]), ("What they say now", x["after"])]), [be(a["staff"], names.get(a["staff"], "the clinician"), "phone", f"Open {names.get(a['staff'], 'their')}'s phone")]
    def two(c, x):
        v = store.get(c, "visits", x["visit"]) or {}; got = notes(c, x["versions"]); names = k.names(c); n = names.get(x["staff"], "the nurse"); kept = [u for u in x["versions"] if got.get(u)]; pick = next((b["picked_by"] for b in got.values() if b.get("picked_by")), None)
        stats = [("Versions kept", len(kept), "One from each device", "mint" if len(kept) == 2 else "red"), ("Picked", "Not yet" if not pick else "Phone" if pick["kept"] == x["versions"][0] else "Tablet", "Only the nurse can" if not pick else f"By {names.get(pick['person'], '')}", "warn" if not pick else "mint")]
        rows = [["Is the visit held off the claim?", v.get("held") or "Not any more. One was picked"], [f"{n} tried to sign it", x["sign"] or "It went through"], [f"{x['manager']}, their manager, tried to pick", x["pick"] or "It went through"]]
        return stats, d.flush(f"{who(c, [x['patient']]).get(x['patient'], 'The visit')}, {VISIT.get(v.get('visit_type'), 'Visit').lower()}", d.table(["What happened", "What FAITH said"], rows, stacks=True)), "", [be(x["staff"], n, "phone", f"Open {n}'s phone and pick")]
    def day(c, x):
        vs = visit_of(c, [i for i, _ in x["visits"]]); got = notes(c, [u for _, u in x["visits"]]); folk = who(c, [r["pid"] for r in vs.values()]); n = k.names(c).get(x["staff"], "the clinician"); signed = [i for i, u in x["visits"] if (got.get(u) or {}).get("signed_by")]
        stats = [("Visits made with no signal", len(x["visits"]), f"By {n}"), ("Signed and here", len(signed), "", "mint" if len(signed) == len(x["visits"]) else "red"), ("Things the phone sent", x["sent"], f"{x['kept']} kept" + (f", {x['sent'] - x['kept']} turned away" if x["sent"] != x["kept"] else ""), "mint" if x["sent"] == x["kept"] else "red"), ("Already here the second time", x["twice"], "Nothing was written again" if x["twice"] == x["sent"] else "Some were written twice", "mint" if x["twice"] == x["sent"] else "red")]
        rows = [[d.link(folk.get(vs[i]["pid"], i), f"/patients/{vs[i]['pid']}", cls="cyan"), VISIT.get(vs[i]["body"]["visit_type"], "Visit"), at(vs[i]["body"].get("arrived")), at(vs[i]["body"].get("left")), d.tag("Signed", "mint") if i in signed else d.tag("Not signed", "red")] for i, _ in x["visits"] if i in vs]
        more = d.txt(f"{many(x['left'], 'visit')} on that day {'was' if x['left'] == 1 else 'were'} left alone, because {'it needs' if x['left'] == 1 else 'they need'} scores a made-up phone can't give or somebody had started already.") if x["left"] else ""
        return stats, d.flush("The day", d.table(["Patient", "Visit", "Arrived", "Left", "Note"], rows, stacks=True)), j(*[d.note("Turned away", w, "red") for w in x["lost"]], more), [be(x["staff"], n, "phone", f"Open {n}'s phone")]
    def route(c, x):
        got = notes(c, [u for u, _, _ in x["notes"]]); vs = visit_of(c, [i for _, i, _ in x["notes"]]); names, folk = k.names(c), who(c, [r["pid"] for r in vs.values()]); st = lambda u: (got.get(u) or {}).get("chart_state") or "draft"
        there = c.execute("select count(*) n, count(distinct key) d from outside where service = 'chart' and key = any(%s)", ([u for u, _, _ in x["notes"]],)).fetchone(); n = {s: sum(st(u) == s for u, _, _ in x["notes"]) for s in READ}
        stats = [("Signed notes", sum(bool((got.get(u) or {}).get("signed_by")) for u, _, _ in x["notes"]), f"Of {len(x['notes'])}"), ("In the chart", n["arrived"], "The chart gave each a number", "mint"), ("Stuck", n["stuck"], "Safe here, and each says why", "red" if n["stuck"] else "mint"), ("Copies the chart has", there["n"], "One of each" if there["n"] == there["d"] else "Some are there twice", "mint" if there["n"] == there["d"] else "red")]
        rows = [[d.sub(folk.get(vs[i]["pid"], i) if i in vs else i, names.get(s, s)), d.tag(*READ[st(u)]), ((got.get(u) or {}).get("proof_of_arrival") or {}).get("why") or ((got.get(u) or {}).get("proof_of_arrival") or {}).get("chart_number") or ""] for u, i, s in sorted(x["notes"], key=lambda y: st(y[0]) != "stuck")]
        return stats, d.flush("The fifty notes", d.table(["Note", "Where it is", "What the chart said"], rows, stacks=True)), "", []
    def money(c, x):
        l = c.execute("select cost, result from ai_use where month = %s order by use_id", (x["month"],)).fetchall(); told = c.execute("select words from notice where once_key like %s order by notice_id", (f"%{x['month']}%",)).fetchall(); so, rows, was = 0, [], 0
        for i, r in enumerate(l, 1):
            was, so = so, so + (float(r["cost"]) if r["result"] == "made" else 0); rows.append([i, f"${float(r['cost']):.2f}", f"${so:.2f}", d.tag("Refused, and never made", "red") if r["result"] != "made" else d.tag("Made, and you're told", "warn") if was < x["tell"] <= so else d.tag("Made", "mint")])
        stats = [("Calls made", sum(r["result"] == "made" for r in l), f"${x['cost']:.2f} each, and none of it real"), ("Reached", f"${so:.2f}", f"The limit is ${x['stop']:g}", "warn"), ("Calls refused", sum(r["result"] != "made" for r in l), "Two tries, both turned away", "red"), ("A note written after the stop", many(x["lines"], "line"), f"All {x['own']} in the clinician's own words, and {many(x['asks'], 'thing')} still asked for", "mint")]
        return stats, d.flush("Every call", d.table(["Call", "What it would cost", "The month so far", "What happened"], rows)), d.panel("What you're told", d.stack(*[el("p", r["words"].replace(x["month"], "the made-up month")) for r in told])), [d.btn("AI cost, the real one", "/ai")]
    def office(c, x):
        (a, an, na), (b, bn, nb) = x["offices"]; bad = [t for t in x["tries"][1:] if t[2]]
        codes = c.execute("select id from family_try where person_id = %s and kind = 'code' and not used and ends > now() order by made desc limit 1", (x["seats"][0],)).fetchone(); tel = scenes.SEATS[0][1]
        stats = [(f"{an} sent", na, "Referrals"), (f"{bn} sent", nb, "Referrals"), ("Of the other office's patients it got", sum(t[2] for t in x["tries"][1:]), f"In {len(x['tries']) - 1} tries", "red" if bad else "mint")]
        door = d.panel("Be that office yourself", d.stack(d.rows([("The office's own front door", d.link("/office", "/office", cls="cyan")), ("The number to type", f"{tel[:3]}-{tel[3:6]}-{tel[6:]}"), ("The code on their made-up phone", f"{int(app.digest('office code ' + codes['id']), 16) % 10**6:06d}" if codes else "Ask for one there, then open this page again")]), d.txt("This is practice, so only you see the code here.")))
        return stats, d.flush(f"What {an} asked for", d.table(["What it asked for", "There were", "It got"], [[t, many(n, "patient"), d.tag(f"{got}", "mint" if (got == n) == (i == 0) and (i == 0 or not got) else "red")] for i, (t, n, got) in enumerate(x["tries"])], stacks=True)), door, []
    SEE = dict(chart=chart, drafter=drafter, two=two, day=day, route=route, money=money, office=office)

    def look(l): return el("ul", *[el("li", d.icon("check", 18, "ico cyan"), el("span", x)) for x in l], cls="scene-look")
    def proof(l): return el("details", el("summary", "What proves it"), el("ul", *[el("li", el("code", x)) for x in l]))

    @new(k, app, "SCN", HERE, [], "Staged scenes", "Eight things that go wrong in real life and can't sit in a file. Start one, watch what FAITH does, and end it.", "Ending a scene goes back to the place saved before it. What it wrote is set aside and never deleted.", area="FAITH", role="Founder", only={"Founder"})
    def scenes_page():
        if g.me["role"] != "Founder": return k.refuse("The staged scenes")
        with k.seen() as c:
            s, now = scenes.running(c), k.now(c); k.note(c, "read", "The staged scenes"); left = leave.current(c)
            seen = SEE[s["key"]](c, s["got"]) if s else None
        on = bool(s) and s["key"] not in scenes.OVER; x = next((y for y in ALL if s and y[0] == s["key"]), None); busy = f"End “{NAME[s['key']]}” first" if on else None; top = ""
        if s:
            stats, rows, more, go = seen; step = (s["got"] or {}).get("step")
            head = d.panel(x[2], d.stack(d.txt(f"Started from {at(s['was'])}. It's {now:%b %-d, %-I:%M %p} in the practice agency now." if on else "It ended by itself. Nothing in the agency changed."), d.wrap("scene-two", d.stack(el("b", "What to look for"), look(x[4])), d.stack(*[y for y in go if y], proof(x[5])))), d.tag("Running" if on else "Over", "warn" if on else "mint"))
            foot = d.wrap("panel scene-end", d.flex(d.do(step, HERE + "/next", "primary") if step else "", d.btn("End the scene", open="end", tone="" if step else "primary")), d.txt("The first page you open after a scene starts or ends is slow, because FAITH works every patient out again.")) if on else ""
            top = d.wrap("fh-pile", head, d.stats(*stats), foot, rows, more)
        def card(key, req, name, what, see, tests):
            go = d.btn("Open the leaving page", k.url("LEV")) if key == "leaving" else d.btn("Start it", open="go-" + key, off=busy)
            state = d.tag("An export is waiting", "warn") if key == "leaving" and left else d.tag(req)
            return d.panel(name, d.wrap("scene-card", d.stack(el("p", what), look(see), proof(tests)), d.flex(go)), state)
        sure = [d.dialog("go-" + key, name, d.form(f"{HERE}/{key}/start", d.txt(what), d.txt("It's all made up, and nothing is spent." if key in scenes.OVER else "FAITH saves your place first. The scene moves the clock and writes in made-up charts, and ending it sets all of that aside. It takes a minute or two to set up."), save="Start it")) for key, _, name, what, _, _ in ALL if key != "leaving"] if not on else [
            d.dialog("end", "End the scene?", d.form(HERE + "/end", d.txt(f"It will be {at(s['was'])} again. Everything written in this practice agency since the scene started is set aside, for every patient, whoever wrote it. Nothing is deleted."), save="End it"))]
        return k.desk("SCN", d.wrap("fh-pile", top, d.wrap("scene-grid", *[card(*y) for y in ALL if not (on and y[0] == s["key"])])), actions=[d.btn("The practice page", "/practice")], dialogs=sure)

    def change(path, f):
        def go(**v):
            if not boss(): return k.refuse("The staged scenes")
            try: said = f(**v)
            except line.Not as e: return k.back(str(e), to=HERE)
            return k.back(said, to=HERE)
        go.__name__, go.__doc__ = f.__name__, f.__doc__; k.change(path)(go)
    def log(did, key):
        with scenes.boss(k) as c: k.note(c, "changed", did, None, scene=key)
    def start_scene(key):
        if key not in scenes.START: raise line.Not("That isn't one of the scenes.")
        log("Started a staged scene", key); scenes.start(k, key, NAME[key]); return f"{NAME[key]}. What to look for is at the top." if key not in scenes.OVER else "Done. It ended by itself."
    def next_scene(): scenes.go_on(k); log("Went on with a staged scene", ""); return "Done. The numbers are read back from the record."
    def end_scene(): n = scenes.end(k); log("Ended a staged scene", ""); return f"Everything is back where it was. {many(n, 'thing')} written since {'is' if n == 1 else 'are'} set aside."
    change(HERE + "/<key>/start", start_scene); change(HERE + "/next", next_scene); change(HERE + "/end", end_scene)
