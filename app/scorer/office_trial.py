"""Controlled trials of HH-703 from referral checks and episode records onwards.

    python3 scorer/office_trial.py --seed 0 --runs 10
    python3 scorer/office_trial.py --null

These are deliberately strong, balanced signals in invented data. This checks
the office worker, not the packet reader, the original key or outside cases.
No database, stored results or patient files are read or written.
"""
import argparse
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from faith.engine import Agency, Patient, Row, partners


def agency(seed, *, null=False):
    """Randomize identities and records. Only the scorer gets the assignments."""
    rng = random.Random(seed)
    ag = Agency(datetime(2026, 12, 31), None)
    made = defaultdict(list)
    keys = [f"OFF-{n}" for n in rng.sample(range(10000, 100000), 25)]
    names = rng.sample(range(1000, 10000), 25)
    poor = set(keys[:4]) if not null else set()
    # Each office has two groups of 20, home and hospital. In each group,
    # controls have 2 declining and 2 frequently hospitalized cases. Each
    # high-acuity office has 16 of those cases, with a different mix.
    mix = dict(zip(keys[4:7], [(14, 2), (2, 14), (8, 8)])) if not null else {}
    rng.shuffle(keys)  # The order offices reach the engine must not encode either assignment.
    referrals = []
    for office, name in zip(keys, names):
        ag.loose.add("referral-offices", office, "West", datetime(2026, 1, 1),
                     dict(name=f"Practice {name}", branch="West", kind="Clinic", made_up=True))
        decline, frequent = mix.get(office, (2, 2))
        for hospital in (False, True):
            reasons = ["A"] * decline + ["B"] * frequent + ["C"] * (20 - decline - frequent)
            rng.shuffle(reasons)
            # Match controls within each source. Draw packet gaps independently
            # of reason and outcome, 60% versus 10% in the other offices.
            gaps = set(rng.sample(range(20), 12 if office in poor else 2))
            for i, reason in enumerate(reasons):
                referrals.append((office, hospital, reason, i in gaps))
    rng.shuffle(referrals)
    checks = ("order", "medicines", "who-signs", "homebound")
    for i, (office, hospital, reason, gap) in enumerate(referrals):
        pid, rid = f"CASE-{i}", f"REF-{i}"
        p = ag.patients[pid] = Patient(pid, ag.now)
        arrived = datetime(2026, 1, 1, 9) + timedelta(days=rng.randrange(300))
        start = arrived.date() + timedelta(days=1)
        end = start + timedelta(days=28)
        when = arrived.isoformat()
        pages = [dict(kind="Hospital discharge summary" if hospital else "Home health referral order")]
        source = dict(office=dict(id=office), referring=None, will_sign=None)
        made["referral"].append(Row(rid, pid, "West", dict(
            arrived=dict(at=when, landed=when), came_from=source, pages=pages,
            why_home=f"Reason {reason}", status="accepted", promised=None)))
        missing = rng.choice(checks) if gap else None
        for check in checks:
            key = f"{rid}-{check}"
            result = "not met" if check == missing else "met"
            made["referral-check"].append(Row(key, pid, "West", dict(
                referral=rid, check_id=key, at_arrival=result, result=result)))
        # The engine must learn the usual outcomes for each anonymous reason.
        # A tends to lose function. B usually gains but often returns to hospital.
        baseline = rng.randint(20, 40)
        change = (-5 if reason == "A" else 4) + rng.randint(-2, 2)
        readmitted = rng.random() < (0.65 if reason == "B" else 0.08)
        p.add("after-discharge", pid, "West", ag.now, dict(
            discharged=end.isoformat(), unplanned_hospital_stay=readmitted))
        made["function"].append(Row(pid, pid, "West", dict(
            start=dict(total=baseline), end=dict(total=baseline + change))))
        made["episode-goal"].append(Row(pid, pid, "West", dict(
            started=start.isoformat(), ended=end.isoformat(), ending="the patient was discharged")))
    return ag, made, poor, set(mix)


def trial(seed, *, null=False):
    ag, made, poor, sick = agency(seed, null=null)
    rows = list(partners.offices(ag, made))
    got = {key: body for key, _, _, body in rows}
    expected = Counter(r.body["came_from"]["office"]["id"] for r in made["referral"])
    if len(rows) != 25 or len(got) != 25 or sum(expected.values()) != 1000 or any(
            expected[k] != 40 or b["packet"]["arrived"] != 40 or b["episodes"]["finished"] != 40
            for k, b in got.items()):
        raise ValueError(f"Seed {seed} did not account for 25 offices and 1,000 episodes")
    packets = {k for k, b in got.items() if b["packet"]["stands_out"]}
    acuity = {k for k, b in got.items() if b["episodes"]["sicker"]}
    return Counter(trials=1, referrals=sum(expected.values()), offices=len(got),
                   packets_caught=len(poor & packets), packets_missed=len(poor - packets),
                   packets_false=len(packets - poor), acuity_caught=len(sick & acuity),
                   acuity_missed=len(sick - acuity), acuity_false=len(acuity - sick),
                   acuity_called_poor=len(sick & packets), poor_called_sicker=len(poor & acuity))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0, help="First seed in a consecutive series")
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--null", action="store_true", help="Give every office the control mix")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    total = Counter()
    for seed in range(args.seed, args.seed + args.runs):
        counts = trial(seed, null=args.null)
        total.update(counts)
        errors = [f"{k}={v}" for k, v in counts.items() if k.endswith(("_missed", "_false")) and v]
        if errors:
            print(f"Seed {seed}  " + "  ".join(errors))
    print("Controlled synthetic trials only. The original key and outside exam are separate checks.")
    print(f"Seeds {args.seed} through {args.seed + args.runs - 1}  "
          f"{total['offices']} offices  {total['referrals']} referrals")
    for kind in ("packets", "acuity"):
        print(f"{kind}  {total[kind + '_caught']} caught  {total[kind + '_missed']} missed  "
              f"{total[kind + '_false']} false")
    print(f"{total['acuity_called_poor']} high-acuity offices called poor senders  "
          f"{total['poor_called_sicker']} poor senders called high acuity")
    return int(any(v for k, v in total.items() if k.endswith(("_missed", "_false"))))


if __name__ == "__main__":
    sys.exit(main())
