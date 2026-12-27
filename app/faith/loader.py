"""Brings a made-up agency in. It reads three folders and refuses every other path, the answer key above all (HH-714)."""
import csv, glob, json, os
from psycopg.types.json import Jsonb
from werkzeug.security import generate_password_hash
from . import timing, access

MAY_READ = ("agency", "patients", "operations")

class Refused(Exception):
    pass

def safe(base, name):
    base = os.path.realpath(base); full = os.path.realpath(os.path.join(base, name)); rel = os.path.relpath(full, base)
    if rel.split(os.sep)[0] not in MAY_READ:
        raise Refused("FAITH may not read " + rel)
    return full

def rows(base, name):
    with open(safe(base, name), encoding="utf-8", newline="") as h:
        if name.endswith(".csv"):
            yield from csv.DictReader(h)
        else:
            for line in h:
                yield json.loads(line)

KEYS = {"patients": "patient_id", "documents": "doc_id", "visits": "visit_id", "visit-entries": "visit_id", "assessments": "assessment_id", "orders": "order_id", "referrals": "referral_id", "claims": "claim_id",
        "faxes": "fax_id", "promises": "promise_id", "authorizations": "auth_id", "hospital-stays": "stay_id", "complaints": "case_id", "incidents": "case_id", "infections": "case_id", "patient-messages": "message_id",
        "admission-notices": "notice_id", "staff": "staff_id", "practitioners": "practitioner_id", "referral-offices": "office_id", "payers": "payer_id", "branches": "branch"}

def load(c, base, added_by, name, only=None):
    """only: one patient and everything that isn't about a patient, for trying a new copy (HH-718)."""
    files = [f"{d}/{os.path.basename(p)}" for d in MAY_READ for p in sorted(glob.glob(os.path.join(base, d, "*")))]
    get = lambda n: rows(base, n)
    ctx = timing.Context(get)
    staff = {r["staff_id"]: r for r in get("agency/staff.csv")}
    office = {r["office_id"]: r["branch"] for r in get("agency/referral-offices.csv")}
    home = {r["patient_id"]: r["branch"] for r in get("operations/referrals.jsonl")}
    claim_patient = {r["claim_id"]: r["patient_id"] for r in get("operations/claims.jsonl")}
    batch = c.execute("insert into batch(name, added_by) values (%s, %s) returning batch_id", (name, added_by)).fetchone()["batch_id"]
    n = k = 0; leaks = []; team = {}; seen = set(); about = False
    with c.cursor().copy("copy part (source, record_key, patient_id, branch, known_at, body, batch_id) from stdin") as cp:
        for f in files:
            src = f.split("/")[1].rsplit(".", 1)[0]
            if f.startswith("patients/"):
                src = src.split("-", 1)[1]
            for i, r in enumerate(get(f), 1):
                key = r[KEYS[src]] if src in KEYS else f"{src}-{i:05d}"
                if (src, key) in seen:
                    raise ValueError(f"Two records with one name: {src} {key}")
                seen.add((src, key)); n += 1
                p = r.get("patient_id") or claim_patient.get(r.get("claim_id"))
                about = about if i > 1 else bool({"patient_id", "claim_id"} & set(r))          # this whole file is about patients
                if only and p != only and about: n -= 1; continue
                b = home.get(p) or r.get("branch") or office.get(r.get("office_id")) or staff.get(r.get("staff_id") or r.get("rep") or r.get("from"), {}).get("branch") or None
                if src == "visits":
                    q = (r["staff_id"], p)
                for when, body in timing.parts(f, r, ctx):
                    if src == "visits": team[q] = min(when.replace(hour=0, minute=0, second=0), team.get(q, when))          # on the team from the day the visit is on the schedule
                    leaks += timing.leaks(src, when, body)
                    cp.write_row((src, key, p, b, when, Jsonb(body), batch)); k += 1
    c.cursor().executemany("insert into care_team values (%s,%s,%s)", [(*q, t) for q, t in team.items()])
    c.execute("update batch set records=%s, parts=%s where batch_id=%s", (n, k, batch))
    return dict(batch=batch, records=n, parts=k, leaks=leaks)

def people(c, base, password):
    h = generate_password_hash(password)
    c.cursor().executemany("insert into person(person_id,name,role,branch,kind,login,password_hash) values (%s,%s,%s,%s,'person',%s,%s)",
        [(r["staff_id"], f"{r['first']} {r['last']}", r["role"], r["branch"] or None, r["staff_id"].lower(), h) for r in rows(base, "agency/staff.csv")])

def access_rules(c):
    for t, d in (("access_rule", access.RULES), ("write_rule", access.WRITES)):
        c.cursor().executemany(f"insert into {t} values (%s,%s,%s)", [(role, s, scope) for role, x in d.items() for s, scope in x.items()])
    c.cursor().executemany("insert into family_rule values (%s,%s,%s)", [(role, s, f) for role, x in access.FAMILY.items() for s, l in x.items() for f in l])

def rule_library(c, but=(), new=False):
    """new: the made-up agency's policies aren't this agency's. The numbers in them have to be something, so they stay as FAITH's own starting numbers, and say that nobody here has set them."""
    from .rules import library
    cols = library.COLUMNS; c.cursor().executemany(f"insert into library({', '.join(cols)}) values ({', '.join(['%s'] * len(cols))})", [[Jsonb(r[k]) if k == "data" else r[k] for k in cols] for r in map(lambda r: dict(r, source=UNSET, where_in_source="This agency writes its own", exact_words=None, read_on=None, read_by=None, approved_by=None) if new and r["source"].startswith("Agency policy") else r, library.seed()) if r["kind"] not in but])
UNSET = "FAITH's starting number"
