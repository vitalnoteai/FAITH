"""A synthetic review uses the available source records, never the writer's answers."""
from collections import defaultdict
from datetime import datetime
import json
import re

from . import cases, sources
from .wording import Wrong


def events_from(data):
    text = data.decode("utf-8-sig").strip()
    try:
        if text.startswith("["):
            yield from json.loads(text)
        else:
            for line in text.splitlines():
                if line.strip():
                    yield json.loads(line)
    except json.JSONDecodeError as exc:
        raise Wrong("Check the event file. Use one JSON object per line or one JSON array.") from exc


def pair(questions, events):
    charts = defaultdict(list)
    seen = set()
    for e in events:
        if not isinstance(e, dict) or not isinstance(e.get("data"), dict) or any(
            not isinstance(e.get(key), str) or not e[key].strip()
            for key in ("id", "patient_id", "type", "available_at")
        ):
            raise Wrong("Each event needs an ID, patient ID, type, local time and data.")
        if e["id"] in seen: raise Wrong("Repeated event ID")
        seen.add(e["id"])
        # The agency clock is local. Never sort an offset timestamp as local text.
        try:
            at = datetime.fromisoformat(e["available_at"])
        except ValueError as exc:
            raise Wrong("An event needs a valid local date and time.") from exc
        if at.tzinfo or len(e["available_at"]) < 16:
            raise Wrong("Use local dates and times without time-zone offsets.")
        charts[e["patient_id"]].append(dict(e, available_at=at.isoformat(timespec="auto" if at.second or at.microsecond else "minutes")))
    matched = {}
    for pid, history in charts.items():
        cutoff = [e["available_at"] for e in history if e["type"] == "review"]
        if len(cutoff) != 1 or any(e["available_at"] > cutoff[0] for e in history):
            raise Wrong("One review and no future records are allowed in each checkpoint chart")
        profiles = [e["data"] for e in history if e["type"] == "profile"]
        if len(profiles) != 1: raise Wrong("One profile is required per chart")
        identity = sources.identity(profiles[0])
        if identity in matched: raise Wrong("Ambiguous patient match")
        matched[identity] = pid, history, cutoff[0]
    used = set()
    for row in questions:
        if any(row.get(k) for k in cases.ANSWERED): raise Wrong("Use blank practice questions only")
        if row["case_id"] in used: raise Wrong("Repeated practice case")
        used.add(row["case_id"])
        key = sources.face_identity(row["records"])
        if key not in matched: raise Wrong("No unique source chart for " + row["case_id"])
        pid, history, through = matched.pop(key)
        yield pid, sources.snapshot(row, pid, history, through)
    if matched: raise Wrong("Extra patients in the checkpoint stream")


def read(questions, events):
    """Accept paired delimited tables, or a single table with per-row source_events JSON."""
    names, rows = cases.sheet(questions)
    if not rows or not set(cases.ASKED) <= set(names):
        raise Wrong("Use a practice file with all six question columns and at least one chart.")
    if len(names) != len(set(names)) or set(names) - {*cases.COLUMNS, "source_events"}:
        raise Wrong("Check for repeated or unexpected columns in the practice file.")
    for i, row in enumerate(rows, 2):
        if row.get("_extra") or row.get("_ate") or any(not row.get(k) for k in cases.ASKED):
            raise Wrong(f"Check the question fields and delimiters on row {i}.")
        if row["written_by_license"] != "SYNTHETIC" or not re.fullmatch(r"PRACTICE-[A-Za-z0-9_-]{1,60}", row["case_id"]):
            raise Wrong(f"Row {i} needs a PRACTICE- case ID and SYNTHETIC in the license field.")
    if "source_events" in names:
        if events:
            raise Wrong("Use either the embedded records or a separate file, never both.")
        charts = []
        patients, ids, questions_seen = set(), set(), set()
        for row in rows:
            batch = list(events_from(row["source_events"].encode()))
            (pid, chart), = pair([row], batch)
            if pid in patients or row["case_id"] in questions_seen or any(e["id"] in ids for e in batch):
                raise Wrong("Repeated patient, question or source event.")
            patients.add(pid)
            questions_seen.add(row["case_id"])
            ids.update(e["id"] for e in batch)
            charts.append((pid, chart))
        return charts
    if not events:
        raise Wrong("Add the checkpoint records. A reduced CSV alone can omit hospital diagnoses.")
    return list(pair(rows, events_from(events)))
