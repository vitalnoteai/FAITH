"""Run paired synthetic checkpoints through the ordinary in-memory engine.

python -m exam.practice practice.csv checkpoints.jsonl output.json
No answer key, release ledger, agency connection or outbound services.
"""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path

from . import cases, exam, sources
from .wording import Wrong


def pair(questions, events):
    charts = defaultdict(list)
    seen = set()
    for e in events:
        if e["id"] in seen: raise Wrong("Repeated event ID")
        seen.add(e["id"])
        charts[e["patient_id"]].append(e)
    matched = {}
    for pid, history in charts.items():
        cutoff = [e["available_at"] for e in history if e["type"] == "review"]
        if len(cutoff) != 1 or any(e["available_at"] > cutoff[0] for e in history):
            raise Wrong("One review and no future records are allowed in each checkpoint chart")
        ids = [e["data"] for e in history if e["type"] == "profile"]
        if len(ids) != 1: raise Wrong("One profile is required per chart")
        person = ids[0]
        identity = f"full name {person['full_name']}, dob {person['dob']},"
        if identity in matched: raise Wrong("Ambiguous patient match")
        matched[identity] = pid, history, cutoff[0]
    used = set()
    for row in questions:
        if any(row.get(k) for k in cases.ANSWERED): raise Wrong("Use blank practice questions only")
        if row["case_id"] in used: raise Wrong("Repeated practice case")
        used.add(row["case_id"])
        faces = [line.split(" | Page, Face sheet | ", 1)[1] for line in row["records"].splitlines() if " | Page, Face sheet | " in line]
        keys = [k for k in matched if len(faces) == 1 and faces[0].startswith(k)]
        if len(keys) != 1: raise Wrong("No unique source chart for " + row["case_id"])
        pid, history, through = matched.pop(keys[0])
        yield pid, sources.snapshot(row, pid, history, through)
    if matched: raise Wrong("Extra patients in the checkpoint stream")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("questions", "events", "output"): parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with args.questions.open(encoding="utf-8-sig", newline="") as q, args.events.open(encoding="utf-8-sig") as events:
        charts = list(pair(csv.DictReader(q), map(json.loads, events)))
    if not charts: raise Wrong("No checkpoints")
    answers = exam.answer([row for pid, row in charts])
    with args.output.open("x", encoding="utf-8") as f:
        json.dump([dict(a, patient_id=pid) for (pid, row), a in zip(charts, answers, strict=True)], f, indent=2, ensure_ascii=False, default=str)
    print(f"Processed {len(answers)} synthetic charts. {sum(bool(a['couldnt']) for a in answers)} with unfinished checks.")


if __name__ == "__main__": main()
