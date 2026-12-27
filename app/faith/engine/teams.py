"""One row for each team and week, so a leader can see hours and miles without seeing a person or anyone's pay (EX03, EX04).

A team is the people in one branch who do one kind of work. Occupational therapy, speech therapy and social work are one person or two
in every branch, so they're counted together. A team that's still under three people keeps its paid hours to itself."""
from collections import defaultdict
from . import works_agency
from .partners import monday
from .windows import day, moment, text

TEAMS = {"nursing": ("Nursing", ("SN",)), "physical": ("Physical therapy", ("PT",)), "other": ("Other therapy and social work", ("OT", "ST", "MSW")), "aides": ("Aides", ("AIDE",))}
OF = {x: t for t, (_, l) in TEAMS.items() for x in l}
JOB = {"RN": "nursing", "LPN": "nursing", "PT": "physical", "PTA": "physical", "OT": "other", "COTA": "other", "ST": "other", "MSW": "other", "AIDE": "aides"}
FEWEST = 3          # people. Claude's own number: with two, either one can work out what the other was paid for

@works_agency("team-week")
def weeks(ag, made):
    staff = {r.key: (r["branch"], JOB[r["role"]]) for r in ag.all("staff") if r["role"] in JOB}; out = defaultdict(lambda: dict(visits=0, visit_minutes=0, miles=0.0, paid=0.0, paid_visit=0.0, paid_miles=0.0, on=set())); crew = defaultdict(set); known = set()
    for p in ag.patients.values():
        for v in p.all("visits"):
            if v["status"] == "done" and v["start"] and v["end"] and v["discipline"] in OF: x = out[(p.branch, OF[v["discipline"]], text(monday(day(v["date"]))))]; x["visits"] += 1; x["visit_minutes"] += (moment(v["end"]) - moment(v["start"])).total_seconds() / 60; x["miles"] += float(v["miles"] or 0)
    for r in ag.all("payroll-weeks"):
        if r["staff_id"] in staff: at = staff[r["staff_id"]]; x = out[(*at, r["week_of"])]; x["paid"] += r["paid_hours"]; x["paid_visit"] += r["visit_hours"]; x["paid_miles"] += r["miles"]; x["on"].add(r["staff_id"]); crew[at].add(r["staff_id"]); known.add(r["week_of"])
    for (branch, team, week), x in sorted(out.items()):
        ok = week in known and len(crew[(branch, team)]) >= FEWEST
        yield f"{branch}:{team}:{week}", None, branch, dict(branch=branch, team=team, week=week, visits=x["visits"], visit_hours=round(x["visit_minutes"] / 60, 1), miles=round(x["miles"], 1), people=len(crew[(branch, team)]), closed=week in known, paid_hours=round(x["paid"], 1) if ok else None, paid_visit_hours=round(x["paid_visit"], 1) if ok else None, paid_miles=round(x["paid_miles"], 1) if ok else None)
