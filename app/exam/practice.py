"""Run paired synthetic checkpoints through the ordinary in-memory engine.

python -m exam.practice practice.csv checkpoints.jsonl output.json
No answer key, release ledger, agency connection or outbound services.
"""
import argparse
import json
from pathlib import Path

from casework import review as exam
from casework.checkpoints import pair, read
from .wording import Wrong


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("questions", type=Path)
    parser.add_argument("events", type=Path, nargs="?")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    charts = read(args.questions.read_bytes(), args.events.read_bytes() if args.events else b"")
    if not charts: raise Wrong("No checkpoints")
    answers = exam.answer([row for pid, row in charts])
    with args.output.open("x", encoding="utf-8") as f:
        json.dump([dict(a, patient_id=pid) for (pid, row), a in zip(charts, answers, strict=True)], f, indent=2, ensure_ascii=False, default=str)
    unfinished = sum(bool(a["couldnt"]) for a in answers)
    print(f"Processed {len(answers)} synthetic charts. {unfinished} with unfinished checks.")
    if unfinished: raise SystemExit(1)


if __name__ == "__main__": main()
