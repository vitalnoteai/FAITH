"""The only code that opens the answer key. It isn't part of the faith package, FAITH can't import it, and it never goes in the release.

    python3 scorer/score.py flags  AGENCY          every kind of flag: caught, missed and false (HH-715)
    python3 scorer/score.py needs  AGENCY          skilled needs found against the ones each patient has (HH-658)
    python3 scorer/score.py adapt                  every entry sorted, every gap asked about, every number taken back (HH-627, 628, 629, 645)
    add --keep "what changed" to write the counts to scorer/results.csv, --only KIND,KIND for some kinds, --show KIND for the patients

It asks FAITH what it found on the last day of the made-up year, then opens the key and counts. It prints counts and not patients, so
whoever is building doesn't learn the answers from it. --show does name them, and results.csv says so when it was used."""
import csv, json, os, subprocess, sys
from collections import defaultdict
from datetime import datetime
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, os.path.dirname(HERE))
from faith import db, engine, settings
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
        done = engine.ensure(s)
        with db.as_person(s, "FAITH-ENGINE") as c: rows = c.execute("select source, patient_id, body from worked_out where source like 'mismatch-%%' or source in ('clock', 'skilled-need-on-a-patient')").fetchall()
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

def score_flags(s, only=None, show=None):
    rows, seconds = found(s); got, seen = flags(rows); real, fine, table = defaultdict(dict), defaultdict(set), []
    for k in lines("planted-mistakes.jsonl"): real[k["kind"]][k["patient_id"]] = k
    for k in lines("looks-wrong-but-is-fine.jsonl"): fine[k["looks_like"]].add(k["patient_id"])
    for kind in sorted(real):
        if only and kind not in only: continue
        g, r = got.get(kind, {}), real[kind]; caught = set(g) & set(r); missed = set(r) - set(g); false = {p for p, st in g.items() if p not in r and st == "open"}; settled = {p for p, st in g.items() if p not in r and st == "settled"}
        quick = sum(1 for p in caught if seen.get((kind, p)) and str(seen[(kind, p)])[:10] <= r[p]["can_be_seen_from"])
        table.append(dict(kind=kind, planted=len(r), caught=len(caught), missed=len(missed), false=len(false), opened_then_settled=len(settled), by_the_day_it_could_be_seen=quick))
        if show == kind: print(f"\n{kind}\n missed: {sorted(missed)}\n false:  {sorted(false)}")
    quiet = [dict(kind=k, planted=len(p), stayed_quiet=len([x for x in p if got.get(LOOKS[k], {}).get(x) != "open" or x in real[LOOKS[k]]])) for k, p in sorted(fine.items()) if k in LOOKS and (not only or LOOKS[k] in only)]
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

def show_table(rows):
    if not rows: print("Nothing to count yet."); return
    w = {k: max(len(k.replace("_", " ")), *(len(str(r[k])) for r in rows)) for k in rows[0]}; print("  ".join(k.replace("_", " ").ljust(w[k]) for k in w))
    for r in rows: print("  ".join(str(r[k]).ljust(w[k]) for k in w))

def keep(what, note, rows):
    p = os.path.join(HERE, "results.csv"); new = not os.path.exists(p); sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    with open(p, "a", newline="", encoding="utf-8") as h:
        w = csv.writer(h); w.writerow(["at", "after_commit", "what", "note", "kind", "planted", "caught", "missed", "false"]) if new else None
        for r in rows: w.writerow([datetime.now().strftime("%Y-%m-%d %H:%M"), sha, what, note, r["kind"], r["planted"], r.get("caught", r.get("stayed_quiet")), r.get("missed", r["planted"] - r.get("stayed_quiet", 0)), r.get("false", "")])

def main():
    a = sys.argv[1:]; opt = lambda n: a[a.index(n) + 1] if n in a else None; what, s = a[0], None if a[0] == "adapt" else settings.load(a[1]); note = opt("--keep"); show = opt("--show"); note = f"{note} (patients shown for {show})" if note and show else note
    if what == "flags":
        t, quiet, sec = score_flags(s, set(opt("--only").split(",")) if opt("--only") else None, show); show_table(t); print(); show_table(quiet)
        n = {k: sum(r[k] for r in t) for k in ("planted", "caught", "missed", "false")}; print(f"\n{n['caught']} of {n['planted']} caught, {n['missed']} missed, {n['false']} false. Worked out in {sec} seconds"); note and keep("flags", note, t) or note and keep("only looks wrong", note, quiet)
    if what == "adapt":
        import adapt_score
        t = adapt_score.score("--wrong" in a); show_table(t); n = {k: sum(r[k] for r in t if r["kind"][:4] != "gap:" and r["kind"] != "number taken back") for k in ("planted", "caught", "missed", "false")}
        print(f"\n{n['caught']} of {n['planted']} lines in the section the key has, {n['false']} somewhere else, {n['missed']} not whole or not there"); note and keep("ADAPT", note, t)
    if what == "needs":
        t, exact, of, sec = score_needs(s); show_table(t); print(f"\nThe whole list is right for {exact} of {of} patients. Worked out in {sec} seconds"); note and keep("skilled needs", note, t)
if __name__ == "__main__": main()
