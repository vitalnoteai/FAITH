"""Replay the fictional year with a new referral network, without touching the agency or its key.

Keep branch and volume. Concentrate three declining trajectories in three offices,
then rerun intake and the office worker. No office is assigned bad paperwork.
"""
import argparse
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from faith import db, engine, settings
from faith.engine import partners
from faith.rules import library


# The three 'decline' trajectories from data/made-up-agency/build/bank.py.
# No measured outcome, FAITH classification or office key enters the assignment.
DECLINE = {"airway tube needing suction", "several unstable conditions",
           "advanced dementia with weight loss"}


def assign(records, seed, control=False):
    """A fixed number of slots per office. Assign each original chart once, within its own branch."""
    rng = random.Random(seed)
    by_branch = defaultdict(list)
    for r in records:
        by_branch[r["branch"]].append(r)
    slots = {b: Counter(r["office_id"] for r in rows) for b, rows in by_branch.items()}
    candidates = {b: sorted(o for o, n in sizes.items() if 15 <= n <= 30)
                  for b, sizes in slots.items()}
    branches = rng.sample(sorted(b for b in candidates if candidates[b]), 3)
    targets = {} if control else {b: rng.choice(candidates[b]) for b in branches}
    routing = {}
    for b, rows in sorted(by_branch.items()):
        target = targets.get(b)
        if target:
            n = slots[b][target]
            high = [r for r in rows if r["reason"] in DECLINE]
            other = [r for r in rows if r["reason"] not in DECLINE]
            count = round(0.7 * n)
            chosen = rng.sample(high, count) + rng.sample(other, n - count)
            routing.update((r["patient_id"], target) for r in chosen)
        remaining = [r["patient_id"] for r in rows if r["patient_id"] not in routing]
        offices = sorted(o for o in slots[b].elements() if o != target)
        rng.shuffle(offices)
        routing.update(zip(remaining, offices, strict=True))
    if len(routing) != len(records) or Counter(routing.values()) != Counter(r["office_id"] for r in records):
        raise ValueError("An office volume or patient count changed")
    return routing, set(targets.values())


def replay(s, seed, control):
    with db.connect(s, "owner") as c:
        c.execute("set transaction read only")
        last = c.execute("""select max(known_at) as t from part join batch using (batch_id)
                            where added_by = 'FAITH-LOADER'""").fetchone()["t"]
        parts = c.execute("""select known_at, part_id, source, record_key, patient_id, branch, body
                             from part join batch using (batch_id)
                             where added_by = 'FAITH-LOADER' and source <> 'chart-activity'
                             order by known_at, part_id""")
        ag = engine.build((tuple(r.values()) for r in parts), last, library.read(c))
    referrals = [r for _, p in sorted(ag.patients.items()) for r in p.all("referrals")]
    if len(referrals) != 1000 or len(ag.patients) != 1000 or len(ag.all("referral-offices")) != 25:
        raise ValueError("This replay needs the full fictional agency")
    routing, expected = assign([r.body for r in referrals], seed, control)
    for r in referrals:
        destination = routing[r.patient]
        r.body.update(office_id=destination, rep=ag.get("referral-offices", destination)["rep"])
    made = engine.work(ag)
    if made[engine.TROUBLE] or len(made["referral"]) != 1000 or any(
            r.body["came_from"]["office"]["id"] != routing[r.patient] for r in made["referral"]):
        raise ValueError("The replay could not confirm all 1,000 referrals through intake")
    results = {o: data for o, _, _, data in partners.offices(ag, made)}
    if len(results) != 25 or sum(x["packet"]["arrived"] for x in results.values()) != 1000:
        raise ValueError("The office count did not include every referral")
    flagged = {o for o, x in results.items() if x["episodes"]["sicker"]}
    poor = {o for o, x in results.items() if x["packet"]["stands_out"]}
    print(f"Separate replay, seed {seed}, 1,000 referrals. Higher acuity: {len(expected & flagged)} caught, "
          f"{len(expected - flagged)} missed, {len(flagged - expected)} extra. "
          f"Packet patterns: {len(poor)} including {len(poor & expected)} of the assigned higher-acuity offices.")
    return int(flagged != expected or bool(poor))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agency")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--control", action="store_true", help="Random assignment within each branch")
    args = parser.parse_args()
    sys.exit(replay(settings.load(args.agency), args.seed, args.control))
