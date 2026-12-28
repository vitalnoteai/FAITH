"""Build a separate, reproducible fictional year for the referring-office test.

Run in a fresh interpreter: python -I scorer/referral_benchmark.py NEW_DIRECTORY

The original public builder creates the patient plan and plants packet faults.
Before it writes any chart, route patients according to the offices' published
profiles. No outcome, detector, result or answer file informs routing.
"""
import argparse
import json
import random
import runpy
import sys
from collections import Counter
from pathlib import Path


VERSION = "referrals-v2"
SEED = 20261228
BUILD = Path(__file__).resolve().parents[2] / "data" / "made-up-agency" / "build"
HOSPITAL_SOURCES = {"Hospital", "Surgeon office", "Rehab center"}

# In this fictional year the three branches with a higher-acuity sender have
# 25, 30 and 28 declining trajectories. A fixed exposure gives a clear signal,
# leaves declining cases among peers and fits each branch without changing
# a single patient template. This is a strong-signal test, not a prevalence estimate.
PER_HIGH, DECLINE_PER_HIGH = 25, 17


def routes(patients, offices, templates, seed=SEED):
    """Plan the entire year using only information set before chart generation."""
    rng = random.Random(seed)
    dest = {p["id"]: p["office"] for p in patients}
    poor = {k for k, o in offices.items() if o["packets"] == "Poor"}
    high = {k for k, o in offices.items() if o["patients"] == "Sicker than most"}
    if len(high) != 3 or len(poor) != 4 or high & poor or len({offices[k]["branch"] for k in high}) != 3:
        raise ValueError("Expected four poor senders and three separate case mixes in distinct branches")

    def decline(p):
        return templates[p["tpl"]]["traj"] == "decline"

    def eligible(p, office):
        return (office["branch"] == p["branch"] and
                (not templates[p["tpl"]]["hosp"] or office["kind"] in HOSPITAL_SOURCES))

    for target in sorted(high):
        office = offices[target]
        # Keep every poor-sender chart and the walkthrough patient at their
        # original offices. Prefer retaining existing assignments when possible.
        pool = [p for p in patients if p["office"] not in poor and p["event"] != "story"
                and eligible(p, office)]
        rng.shuffle(pool)
        pool.sort(key=lambda p: p["office"] != target)
        selected = set()
        for difficult, n in ((True, DECLINE_PER_HIGH), (False, PER_HIGH - DECLINE_PER_HIGH)):
            group = [p["id"] for p in pool if decline(p) == difficult]
            if len(group) < n:
                raise ValueError("Insufficient eligible patients to build the specified mix")
            selected.update(group[:n])
        for p in pool:
            if p["id"] in selected:
                dest[p["id"]] = target
            elif p["office"] == target:
                # Redistribute displaced referrals by the original sampling weights.
                peers = [k for k, o in offices.items() if k not in poor | high and eligible(p, o)]
                dest[p["id"]] = rng.choices(peers, [offices[k]["weight"] for k in peers])[0]

    volumes = Counter(dest.values())
    declining = Counter(dest[p["id"]] for p in patients if decline(p))
    if len(dest) != len(patients) or len(dest) != 1000 or set(volumes) != set(offices) or len(offices) != 25:
        raise ValueError("The benchmark needs 1,000 distinct patients and all 25 offices")
    for p in patients:
        to = dest[p["id"]]
        if not eligible(p, offices[to]):
            raise ValueError("Referral routed outside its branch or setting")
        if (to in poor or p["office"] in poor or p["event"] == "story") and to != p["office"]:
            raise ValueError("A fixed referral changed")
    if any(volumes[k] != PER_HIGH or declining[k] != DECLINE_PER_HIGH for k in high):
        raise ValueError("Assigned case mix does not match the benchmark design")
    return dest, dict(version=VERSION, seed=seed, referrals=len(dest), offices=len(volumes),
                      decline=sum(declining.values()), high_offices=len(high), poor_offices=len(poor),
                      per_high=PER_HIGH, decline_per_high=DECLINE_PER_HIGH,
                      rerouted=sum(dest[p["id"]] != p["office"] for p in patients))


def check_links(agency, dest):
    """Check generated records without consulting any answer file."""
    data = agency.W.rows
    doctors = {d["practitioner_id"]: d["office_id"] for d in agency.DOCS}
    refs = data["operations/referrals.jsonl"]
    faxes = [f for f in data["operations/faxes.jsonl"] if f["direction"] == "In"]
    for rows in (refs, faxes):
        if len(rows) != len(dest) or {r["patient_id"] for r in rows} != set(dest):
            raise ValueError("Expected one referral and one incoming fax per patient")
    for r in refs:
        office = dest[r["patient_id"]]
        if (r["office_id"] != office or doctors[r["ordering_practitioner"]] != office
                or r["rep"] != agency.OFF[office]["rep"]
                or agency.OFF[doctors[r["following_practitioner"]]]["kind"] == "Hospital"):
            raise ValueError("Referral has an inconsistent office, representative or doctor")
    for f in faxes:
        office = dest[f["patient_id"]]
        if f["from_office"] != office or f["route"] != agency.OFF[office]["route"]:
            raise ValueError("Incoming fax does not match the referral")
    for r in data["operations/promises.jsonl"]:
        if r["rep"] != agency.OFF[dest[r["patient_id"]]]["rep"]:
            raise ValueError("Promise assigned to the wrong representative")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    out = args.destination.resolve()
    if out.exists() or out.is_relative_to(BUILD.parent):
        parser.error("Choose a new directory outside the original made-up agency")
    # The upstream modules share a single plan and RNG. Import exactly once in
    # this process and allow their normal chart builder to create all related rows.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(BUILD))
    import agency
    dest, summary = routes(agency.PL, agency.OFF, agency.TPL, args.seed)
    for patient in agency.PL:
        patient["office"] = dest[patient["id"]]
    out.mkdir(parents=True, exist_ok=False)
    sys.argv = [str(BUILD / "generate.py"), str(out)]
    runpy.run_path(sys.argv[0], run_name="__main__")
    check_links(agency, dest)
    report = json.dumps(summary, sort_keys=True, indent=2)
    (out / "benchmark.json").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
