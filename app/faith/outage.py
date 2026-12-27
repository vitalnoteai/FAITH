"""The chart stops answering for hours, and starts again (HH-691).

While it's down, everybody still has today's visits, addresses, allergies and high-risk medicines, each with how old it is, on a
desk and on a phone. Visits are made and signed in FAITH as on any day, and nothing is sent to a chart that can't take it.
When it's back, each visit somebody wrote about here is held beside what the chart says about the same one. When they agree,
that's the end of it. When they don't, what was written here stands until a person says which is right. The chart's copy is set
aside and never deleted, so no visit and no note is there twice."""
from datetime import datetime
from . import db, line, people, store, words
from .reading import packet

SAME = [("status", "Whether it was made"), ("staff_id", "Who went"), ("date", "The day"), ("start", "Arrived"), ("end", "Left")]
FEED = "the-chart"
iso = lambda t: t and t.isoformat(timespec="minutes")

def down(c):
    """When the chart last answered, while it isn't answering. None on any other day."""
    return c.execute("select case when chart_stopped <= now_at then chart_stopped end t from agency_clock").fetchone()["t"]

def safety(c, pids, may=lambda source: True):
    """What somebody needs at the door for each patient, from the record as it's stored, with the moment FAITH last heard each one. It waits on nothing FAITH works out."""
    pids = list(set(pids)); out = {}
    for r in c.execute("select patient_id, merged(body order by known_at, part_id) b, max(known_at) filter (where body ? 'allergies') al, max(known_at) filter (where body ? 'address') ad, max(known_at) filter (where body ? 'phone') ph from part where source = 'patients' and patient_id = any(%s) group by patient_id", (pids,)):
        b = r["b"]; out[r["patient_id"]] = dict(address=b.get("address"), address_at=iso(r["ad"]), phone=b.get("phone"), phone_at=iso(r["ph"]), allergies=b.get("allergies") or None, allergies_at=iso(r["al"]), risky=[] if may("medicines") else None, medicines=0, medicines_at=None)
    if may("medicines"):
        for r in c.execute("select patient_id, record_key, body, first_known, last_known from record where source = 'medicines' and patient_id = any(%s) order by patient_id, record_key", (pids,)):
            x, b = out.get(r["patient_id"]), r["body"]
            if not x: continue
            x["medicines_at"] = max(x["medicines_at"] or "", iso(r["last_known"]))
            if b.get("stopped") or not (b.get("now") or b.get("medicine")): continue
            x["medicines"] += 1; said = b.get("now") or b["medicine"]; m = packet.MEDICINES.get((b.get("name") or said.split()[0]).lower().strip(" ,")) or next((v for n, v in packet.MEDICINES.items() if n in said.lower()), {})
            if str(m.get("high_risk")).lower() == "true": x["risky"].append(dict(words=said, group=m.get("group") or "", at=iso(r["last_known"])))
    return out

def last(c):
    """The newest time the chart stopped, whether or not it's back."""
    r = c.execute("select record_key k, body from record where source = 'outage' order by body->>'from' desc, record_key desc limit 1").fetchone(); return r and dict(r["body"], key=r["k"])

def stop(c, me):
    """The founder stops the stand-in chart. One record says when, so a page can say it and the next person can see how long it was."""
    c.execute("select stop_chart(true)"); now = line.now_of(c); store.put(c, "outage", f"OUT-{now:%Y%m%d-%H%M}", dict(outage_id=f"OUT-{now:%Y%m%d-%H%M}", system="The chart", **{"from": iso(now)}, to=None, stopped_by=me), why="The made-up chart stopped answering")

def start(k, c, me):
    """The chart answers again. Matches what was written here meanwhile and sends the notes that waited. What's left to settle shows on each care manager's list until somebody settles it."""
    since = down(c); now = line.now_of(c); o = last(c); key = o["key"] if o and not o.get("to") else f"OUT-{since or now:%Y%m%d-%H%M}"; rows = c.execute("select * from chart_back()").fetchall(); n = dict(same=0, alone=0, open=0)
    for r in rows:
        here, there = r["here"], r["chart"]; differs = [f for f, _ in SAME if (here.get(f) or None) != (there.get(f) or None)] if there else []
        s = "open" if differs or r["other"] else "same" if there else "alone"; n[s] += 1; facts = lambda b: b and {f: b.get(f) for f in [f for f, _ in SAME] + ["visit_type", "discipline", "missed_reason"]}
        store.put(c, "outage-match", f"{r['visit']}@{iso(since)}", dict(visit=r["visit"], outage=key, patient=r["patient"], since=iso(since), here=facts(here), chart=facts(there), other=r["other"], differs=differs, state=s, matched_at=iso(now)), r["patient"], r["branch"], why="Matched a visit to the chart")
    c.execute("select stop_chart(false)"); store.put(c, "outage", key, dict(outage_id=key, system="The chart", **{"from": iso(since)}, to=iso(now), started_by=me, matched=n), why="The made-up chart answers again"); sent = land(k, c)
    return dict(n, sent=sent)

def land(k, c):
    """The signed notes that waited for the chart go to it now, each under its own number, so none lands twice."""
    from .adapt import chart
    n = 0
    for r in c.execute("select record_key k, patient_id pid, body from record where source = 'note-version' and body->>'chart_state' = 'waiting' and body->'proof_of_arrival'->>'down' is not null order by record_key").fetchall():
        b = r["body"]; day = (store.get(c, "visits", b["visit"]) or {}).get("date"); store.put(c, "note-version", r["k"], chart.land(c, b.get("route") or chart.route(k.s), r["k"], b["visit"], b["lines"]["checksum"], day, iso(line.now_of(c))), r["pid"], why="Went to the chart when it came back"); n += 1
    return n

def settle(c, key, keep, me, name, why=None):
    """One visit a person looked at. Says what happened, or raises line.Not when somebody settled it first."""
    line.lock(c, "match " + key); b = store.get(c, "outage-match", key)
    if not b: raise line.Not("That visit isn't on this list.")
    if b["state"] != "open": raise line.Not(f"{b.get('by_name') or 'FAITH'} already settled that one.")
    pid, now = b["patient"], iso(line.now_of(c))
    if keep == "chart":
        vid = b["other"] or b["visit"]; came = c.execute("select chart_was_right(%s, %s) n", (vid, b["since"])).fetchone()["n"]
        if not b["other"]: store.put(c, "visits", vid, {**{f: b["chart"].get(f) for f, _ in SAME}, **({} if came == 0 else {"arrived": None, "left": None}), **({"missed_reason": None} if b["chart"].get("status") != "missed" else {})}, pid, why="The chart was right about this visit")
    store.put(c, "outage-match", key, dict(state="settled", kept=keep, by=me, by_name=name, settled_at=now, why=why or None), pid, why="Settled a visit after the chart came back")

def silent(c, o):
    """Visits planned for the hours the chart was away that nobody has said anything about, here or there."""
    if not o or not o.get("to"): return []
    a, z = o["from"], o["to"]; return [r for d in sorted({a[:10], z[:10]}) for r in people.on_day(c, d) if r["body"]["status"] == "scheduled" and not r["body"].get("arrived") and (r["body"].get("planned_end") or r["body"].get("start") or f"{d}T23:59") <= z]
