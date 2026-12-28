"""The only code that opens the answer key. It isn't part of the faith package, FAITH can't import it, and it never goes in the release.

    python3 scorer/score.py flags  AGENCY          every kind of flag: caught, missed and false (HH-715)
    python3 scorer/score.py needs  AGENCY          skilled needs found against the ones each patient has (HH-658)
    python3 scorer/score.py still  AGENCY          whether FAITH asks if a nurse is still needed when the need is gone, and stays quiet when it isn't (HH-659, 660)
    python3 scorer/score.py adapt                  every entry sorted, every gap asked about, every number taken back (HH-627, 628, 629, 645)
    python3 scorer/score.py offices AGENCY         the offices that send poor packets and the ones that send sicker patients, and whether either is taken for the other (HH-703, 704)
    python3 scorer/score.py offices-v2 AGENCY DIR  check a fresh copy of the corrected year against the original office key
    add --keep "what changed" to write the counts to scorer/results.csv, --only KIND,KIND for some kinds, --show KIND for the patients

It asks FAITH what it found on the last day of the made-up year, then opens the key and counts. It prints counts and not patients, so
whoever is building doesn't learn the answers from it. --show does name them, and results.csv says so when it was used."""
import csv, json, os, re, subprocess, sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, os.path.dirname(HERE))
from faith import db, engine, settings
from scorer.first_visit_audit import first_visits
from scorer.visit_audit import missed_with_reason
KEY = os.path.join(ROOT, "data", "made-up-agency", "answer-key")

# A date that was missed is a flag too. Which date goes with which kind of flag, by the names in registers/FLAGS.csv
DATES = {"first-visit": "first_visit_late", "resumption": "late_resumption", "transfer-record": "transfer_recorded_late", "recertification": "recertification_outside_window", "discharge-summary": "discharge_summary_late",
         "notice-of-admission": "notice_late", "therapy-reassessment": "therapy_check_late", "aide-supervision-skilled": "aide_supervision_late", "order-late": "order_never_signed"}
# What only looks wrong, and the real flag it would be mistaken for
LOOKS = {"walks_alone_needs_two_to_stand": "scores_contradict", "therapist_opened_the_case": "wrong_person_did_assessment", "missed_with_a_reason": "ordered_visit_not_made", "no_improvement_but_still_skilled": "need_ended_visits_went_on",
         "left_home_for_a_good_reason": "homebound_contradicted", "later_start_was_ordered": "first_visit_late", "visit_note_after_start": "visit_note_out_of_window", "lists_differed_and_were_settled": "medicine_lists_disagree",
         "signed_late_but_before_the_claim": "order_never_signed", "observation_is_not_a_transfer": "transfer_recorded_late", "return_serves_as_recert": "recertification_outside_window", "wound_closed_teaching_goes_on": "need_ended_visits_went_on", "denied_in_error": "denied_for_good_reason"}

def lines(name): return [json.loads(l) for l in open(os.path.join(KEY, name), encoding="utf-8")]

def found(s):
    """What FAITH says at the end of the year. The clock goes back to where it was afterwards."""
    with db.connect(s, "owner") as c:
        was = c.execute("select now_at from agency_clock").fetchone()["now_at"]; last = c.execute("select max(known_at) t from part").fetchone()["t"]; c.execute("update agency_clock set now_at = %s", (last,))
    try:
        done = engine.ensure(s, whole=True)          # some flags are counted across the whole agency, so those counts have to be done first
        with db.as_person(s, "FAITH-ENGINE") as c: rows = c.execute("select source, patient_id, body from worked_out where source like 'mismatch-%%' or source in ('clock', 'skilled-need-on-a-patient')").fetchall()
        with db.connect(s, "owner") as c: added = {r["p"] for r in c.execute("select record_key p from part join batch using (batch_id) where source = 'patients' group by 1 having min(batch_id) <> all (select batch_id from batch where added_by = 'FAITH-LOADER')")}          # The key is about the agency's own 1,000, so a patient somebody added isn't scored here
        rows = [r for r in rows if r["patient_id"] not in added]
    finally:
        with db.connect(s, "owner") as c: c.execute("update agency_clock set now_at = %s", (was,))
    return rows, done["seconds"]

def flags(rows):
    """{kind: {patient: "open" or "settled"}}, and when each was first seen."""
    out, seen = defaultdict(dict), {}
    for r in rows:
        b = r["body"]
        if r["source"] == "clock": kind, state = DATES.get(b["limit"]), "open" if b["state"] in ("done late", "overdue") else None; at = b.get("due")
        elif r["source"].startswith("mismatch-"): kind, state, at = b["flag"], "open" if b["state"] == "open" else "settled", b.get("opened_at")
        else: continue
        if kind and state and out[kind].get(r["patient_id"]) != "open": out[kind][r["patient_id"]] = state; seen[(kind, r["patient_id"])] = at
    return out, seen

def score_flags(s, only=None, show=None, audits=None):
    rows, seconds = found(s); got, seen = flags(rows); real, fine, table = defaultdict(dict), defaultdict(set), []
    for k in lines("planted-mistakes.jsonl"): real[k["kind"]][k["patient_id"]] = k
    clean = lines("looks-wrong-but-is-fine.jsonl")
    for k in clean: fine[k["looks_like"]].add(k["patient_id"])
    for kind in sorted(real):
        if only and kind not in only: continue
        g, r = got.get(kind, {}), real[kind]; caught = set(g) & set(r); missed = set(r) - set(g); false = {p for p, st in g.items() if p not in r and st == "open"}; settled = {p for p, st in g.items() if p not in r and st == "settled"}
        quick = sum(1 for p in caught if seen.get((kind, p)) and str(seen[(kind, p)])[:10] <= r[p]["can_be_seen_from"])
        table.append(dict(kind=kind, planted=len(r), caught=len(caught), missed=len(missed), false=len(false), opened_then_settled=len(settled), by_the_day_it_could_be_seen=quick))
        if show == kind: print(f"\n{kind}\n missed: {sorted(missed)}\n false:  {sorted(false)}")
    quiet = [dict(kind=k, planted=len(p), stayed_quiet=len([x for x in p if got.get(LOOKS[k], {}).get(x) != "open" or x in real[LOOKS[k]]])) for k, p in sorted(fine.items()) if k in LOOKS and (not only or LOOKS[k] in only)]
    # Never silently replace a key score. Both checks use the very same findings.
    if audits is not None:
        if not only or "first_visit_late" in only:
            audits["first"] = first_visits(s, got["first_visit_late"])
        if not only or "ordered_visit_not_made" in only:
            audits["missed"] = missed_with_reason(s, rows, clean, real["ordered_visit_not_made"])
    return table, quiet, seconds

def score_needs(s):
    """An extra need isn't always a mistake. The key lists what each patient came for, so this also counts how many extras rest on an order or a referral and on a visit that was made."""
    rows, seconds = found(s); got = defaultdict(set); behind = {(r["patient_id"], r["body"]["kind"]): {f["source"] for f in r["body"]["findings"]} for r in rows if r["source"] == "skilled-need-on-a-patient"}
    stands = lambda p, n: bool(behind.get((p, n), set()) & {"orders", "referrals"}) and bool(behind.get((p, n), set()) & {"documents", "visits"})
    for r in rows:
        if r["source"] == "skilled-need-on-a-patient": got[r["patient_id"]].add(r["body"]["kind"])
    truth = {k["patient_id"]: set(k["skilled_needs"]) for k in lines("patient-truth.jsonl")}; kinds = sorted(set().union(*truth.values(), *got.values())); table = []
    for n in kinds:
        real = {p for p, t in truth.items() if n in t}; g = {p for p in got if n in got[p]}; table.append(dict(kind=n, planted=len(real), caught=len(real & g), missed=len(real - g), false=len(g - real), extras_with_an_order_and_a_note=len([p for p in g - real if stands(p, n)])))
    exact = sum(truth[p] == got.get(p, set()) for p in truth); return table, exact, len(truth), seconds

def evenings(s, days):
    """What FAITH's list says about one patient at the end of each day asked for, from nothing but what had come in by then. {(patient, day): [line]}"""
    from datetime import date, timedelta
    from faith.rules import library
    pick = "select known_at, part_id, source, record_key, patient_id, branch, body from part where source <> 'chart-activity' and patient_id "; out = {}; engine.load()
    with db.connect(s, "owner") as c:
        lib = library.read(c); zone = c.execute("select now_at from agency_clock").fetchone()["now_at"].tzinfo; everyone = [tuple(r.values()) for r in c.execute(pick + "is null order by known_at, part_id")]
        for p, l in days.items():
            mine = [tuple(r.values()) for r in c.execute(pick + "= %s order by known_at, part_id", (p,))]
            for d in sorted(l):
                at = datetime.combine(date.fromisoformat(d) + timedelta(1), datetime.min.time(), zone); made = engine.work(engine.build(iter(sorted((r for r in everyone + mine if r[0] <= at), key=lambda r: r[:2])), at, lib))
                out[(p, d)] = [r.body for r in made["need-line"] if r.body["patient"] == p and r.body["kind"] == "still" and r.body["state"] != "done"]
    return out

NOT_THAT = re.compile(r"improv|plateau|progress|better|steady|no change", re.I)
def score_still(s):
    """Nothing left to do: FAITH asks by the end of the day the key says it can be seen. A wound that closed with teaching still going on, or a patient
    who isn't expected to improve: it stays quiet on the day of the last record the key points to, and never gives lack of improvement as the reason."""
    real = {k["patient_id"]: k["can_be_seen_from"] for k in lines("planted-mistakes.jsonl") if k["kind"] == "need_ended_visits_went_on"}; quiet = defaultdict(dict); table = []
    with db.connect(s, "owner") as c:
        dated = lambda pid, keys: c.execute("select max(coalesce(body->>'date', body->>'dated', known_at::date::text)) d from part where patient_id = %s and record_key = any(%s)", (pid, [str(k.get("record_id") or k.get("key") or k.get("id")) if isinstance(k, dict) else str(k) for k in keys])).fetchone()["d"]
        for k in lines("looks-wrong-but-is-fine.jsonl"):
            if LOOKS.get(k["looks_like"]) == "need_ended_visits_went_on" and k["patient_id"] not in real: quiet[k["looks_like"]][k["patient_id"]] = dated(k["patient_id"], k["evidence"])
    got = evenings(s, {p: {d[:10]} for p, d in [*real.items(), *(x for l in quiet.values() for x in l.items() if x[1])]}); asked = {p for p, d in real.items() if got[(p, d[:10])]}
    table.append(dict(kind="need_ended_visits_went_on", planted=len(real), caught=len(asked), missed=len(real) - len(asked), false=0))
    for name, l in sorted(quiet.items()): loud = {p for p, d in l.items() if d and got[(p, d[:10])]}; table.append(dict(kind=name, planted=len(l), caught=sum(bool(d) for d in l.values()) - len(loud), missed=sum(not d for d in l.values()), false=len(loud)))
    said = [x for l in got.values() for x in l]; return table, sum(bool(NOT_THAT.search(x["why"] + x["whats_in_the_way"])) for x in said), len(said)

def show_table(rows):
    if not rows: print("Nothing to count yet."); return
    w = {k: max(len(k.replace("_", " ")), *(len(str(r[k])) for r in rows)) for k in rows[0]}; print("  ".join(k.replace("_", " ").ljust(w[k]) for k in w))
    for r in rows: print("  ".join(str(r[k]).ljust(w[k]) for k in w))

def keep(what, note, rows, at=None):
    p = os.path.join(HERE, "results.csv"); new = not os.path.exists(p); sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    with open(p, "a", newline="", encoding="utf-8") as h:
        w = csv.writer(h); w.writerow(["at", "after_commit", "what", "note", "kind", "planted", "caught", "missed", "false"]) if new else None
        at = at or datetime.now().strftime("%Y-%m-%d %H:%M")
        for r in rows: w.writerow([at, sha, what, note, r["kind"], r["planted"], r.get("caught", r.get("stayed_quiet")), r.get("missed", r["planted"] - r.get("stayed_quiet", 0)), r.get("false", "")])

def report_audits(audits, table):
    """The results file gets only counts, never a patient or an answer."""
    rows = []
    if "first" in audits:
        a = audits["first"]
        x = a["counts"]
        print(f"Timestamp check on {a['referrals']} referrals ({a['declined']} declined): "
              f"{x['caught']} late starts caught, {x['missed']} missed, {x['false']} false.")
        print(f"Separate data concern: {a['conflicting_times']} assessments precede recorded referral or return home.")
        def meets(r):
            raised = r["caught"] + r["false"]
            return raised >= 20 and r["caught"] * 10 >= raised * 8
        original = sum(meets(r) for r in table)
        timed = sum(meets(x if r["kind"] == x["kind"] else r) for r in table)
        print(f"Kinds at 80% precision or higher with at least 20 alerts: {original}/{len(table)} against the key, "
              f"{timed}/{len(table)} with the independent first-visit clock.")
        rows.append(x)
    if "missed" in audits:
        a = audits["missed"]
        x = a["evidence"]
        print(f"Explained visits: {a['events']} linked, {a['unresolved']} unresolved. "
              f"Quiet for {x['stayed_quiet']} of {x['planted']} patients by visit, "
              f"{a['patient']['stayed_quiet']} by patient alone.")
        if not a["unresolved"]:
            rows.append(x)
    return rows

def office_key(folder):
    with (Path(folder) / "office-truth.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    offices = {r["office_id"] for r in rows}
    poor = {r["office_id"] for r in rows if r["packets"] == "Poor"}
    sick = {r["office_id"] for r in rows if r["patients"] == "Sicker than most"}
    if (len(rows), len(offices), len(poor), len(sick)) != (25, 25, 4, 3) or poor & sick:
        raise ValueError("Expected 25 distinct offices, four poor senders and three other higher-acuity offices.")
    return offices, poor, sick


def validate_mix(referrals, offices, sick):
    """Count the simulator's decline trajectories at intake, independently of FAITH's outcomes."""
    declining = {"advanced dementia with weight loss", "several unstable conditions", "airway tube needing suction"}
    volumes = Counter(r["office_id"] for r in referrals)
    high = Counter(r["office_id"] for r in referrals if r["reason"] in declining)
    if (len(referrals) != 1000 or len({r["patient_id"] for r in referrals}) != 1000
            or len({r["referral_id"] for r in referrals}) != 1000 or set(volumes) != offices):
        raise ValueError("Expected 1,000 distinct referrals and patients across all 25 offices.")
    if sum(high.values()) != 104 or any((volumes[o], high[o]) != (25, 17) for o in sick):
        raise ValueError("The three intended offices must each receive 17 declining cases out of 25 referrals.")
    return volumes


def verified_year(c, base, key, got):
    """Reject mismatched files, agencies and incomplete runs even when the label totals happen to match."""
    offices, _, sick = key
    if office_key(base / "answer-key") != key:
        raise ValueError("The original and regenerated office keys differ.")
    with (base / "operations" / "referrals.jsonl").open(encoding="utf-8") as f:
        raw = [json.loads(line) for line in f]
    volumes = validate_mix(raw, offices, sick)
    loaded = {r["record_key"]: r["body"] for r in c.execute("""
        select record_key, merged(body order by known_at, part_id) as body
        from part where source = 'referrals' group by record_key""")}
    if loaded != {r["referral_id"]: {k: v for k, v in r.items() if k != "made_up"} for r in raw}:
        raise ValueError("The loaded agency does not match the benchmark directory.")
    counts = Counter(r["body"]["status"] for r in c.execute("select body from worked_out where source = 'referral'"))
    if counts != {"accepted": 932, "accepted, not admitted": 34, "declined": 34}:
        raise ValueError("Intake did not account for the full fictional cohort.")
    if c.execute("select 1 from worked_out where source = %s limit 1", (engine.TROUBLE,)).fetchone():
        raise ValueError("At least one agency record could not be computed.")
    if set(got) != offices or any(b["packet"]["arrived"] != volumes[o] for o, b in got.items()):
        raise ValueError("Office volumes do not account for all referrals.")
    small = [b["episodes"] for b in got.values() if b["episodes"]["finished"] < 20]
    if not small or any({"function", "hospital", "visits", "left_whole"} & e.keys() for e in small):
        raise ValueError("The small-office outcome safeguard is missing or untested.")


def score_offices(s, benchmark=None):
    """Run the production workers before consulting either key. Report counts only."""
    with db.connect(s, "owner") as c:
        if benchmark and c.execute("select 1 from batch where added_by <> 'FAITH-LOADER' limit 1").fetchone():
            raise ValueError("Use a fresh agency dedicated to the benchmark.")
        was = c.execute("select now_at from agency_clock").fetchone()["now_at"]; last = c.execute("select max(known_at) t from part").fetchone()["t"]; c.execute("update agency_clock set now_at = %s", (last,))
    try:
        done = engine.ensure(s, whole=True)
        with db.as_person(s, "FAITH-ENGINE") as c: got = {r["record_key"]: r["body"] for r in c.execute("select record_key, body from worked_out where source = 'partner'")}
        key = office_key(KEY)
        _, poor, sick = key
        if benchmark:
            with db.connect(s, "owner") as c:
                verified_year(c, benchmark, key, got)
    finally:
        with db.connect(s, "owner") as c: c.execute("update agency_clock set now_at = %s", (was,))
    rows = count_offices(got, poor, sick)
    if benchmark:
        crossed = sum(got[o]["episodes"]["sicker"] for o in poor)
        rows.append(dict(kind="poor senders not labeled higher acuity", planted=len(poor),
                         caught=len(poor) - crossed, missed=crossed, false=0))
    return rows, done["seconds"]

def count_offices(got, poor, sick):
    p, k = {o for o, b in got.items() if b["packet"]["stands_out"]}, {o for o, b in got.items() if b["episodes"]["sicker"]}; line = lambda kind, real, f: dict(kind=kind, planted=len(real), caught=len(real & f), missed=len(real - f), false=len(f - real))
    return [line("poor packets", poor, p), line("sicker patients", sick, k), dict(kind="sicker patients taken for poor packets", planted=len(sick), caught=len(sick - p), missed=len(sick & p), false=0), dict(kind="a share shown under 20 episodes", planted=sum(b["episodes"]["finished"] < 20 for b in got.values()), caught=sum(b["episodes"]["finished"] < 20 and not b["episodes"]["shown"] for b in got.values()), missed=sum(b["episodes"]["finished"] < 20 and b["episodes"]["shown"] for b in got.values()), false=0)]

def main():
    a = sys.argv[1:]; opt = lambda n: a[a.index(n) + 1] if n in a else None; what, s = a[0], None if a[0] == "adapt" else settings.load(a[1]); note = opt("--keep"); show = opt("--show"); note = f"{note} (patients shown for {show})" if note and show else note
    if what == "flags":
        audits = {}
        t, quiet, sec = score_flags(s, set(opt("--only").split(",")) if opt("--only") else None, show, audits)
        show_table(t); print(); show_table(quiet)
        n = {k: sum(r[k] for r in t) for k in ("planted", "caught", "missed", "false")}
        print(f"\n{n['caught']} of {n['planted']} caught, {n['missed']} missed, {n['false']} false. Worked out in {sec} seconds")
        checked = report_audits(audits, t)
        if note:
            at = datetime.now().strftime("%Y-%m-%d %H:%M")
            keep("flags", note, t, at)
            keep("only looks wrong", note, quiet, at)
            keep("record audit", note, checked, at)
    if what == "adapt":
        import adapt_score
        t = adapt_score.score("--wrong" in a); show_table(t); n = {k: sum(r[k] for r in t if r["kind"][:4] != "gap:" and r["kind"] != "number taken back") for k in ("planted", "caught", "missed", "false")}
        print(f"\n{n['caught']} of {n['planted']} lines in the section the key has, {n['false']} somewhere else, {n['missed']} not whole or not there"); note and keep("ADAPT", note, t)
    if what == "offices":
        t, sec = score_offices(s); show_table(t); print(f"\nWorked out in {sec} seconds"); note and keep("offices", note, t)
    if what == "offices-v2":
        base = Path(a[2])
        manifest = json.loads((base / "benchmark.json").read_text(encoding="utf-8"))
        if manifest["version"] != "referrals-v2":
            raise SystemExit("This command requires a referrals-v2 benchmark.")
        run = f"referrals-v2 seed {manifest['seed']}"
        t, sec = score_offices(s, base)
        print(f"{run}. Verified 1,000 referrals, 25 offices and the original office key.")
        show_table(t)
        if note: keep("offices-v2", f"{run} {note}", t)
        if any(r["missed"] or r["false"] for r in t):
            raise SystemExit("Office benchmark failed.")
        print(f"Office benchmark passed in {sec} seconds.")
    if what == "still":
        t, why, of = score_still(s); show_table(t); print(f"\nA kind that only looks like it counts as caught when FAITH stays quiet. {of} times FAITH asked, and {why} of them gave lack of improvement as the reason"); note and keep("still needed", note, t)
    if what == "needs":
        t, exact, of, sec = score_needs(s); show_table(t); print(f"\nThe whole list is right for {exact} of {of} patients. Worked out in {sec} seconds"); note and keep("skilled needs", note, t)
if __name__ == "__main__": main()
