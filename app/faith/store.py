"""One place to write. Everything FAITH or a person adds becomes a new part of a record at the agency's own time, and nothing is
ever changed or removed. The database checks who may write what, so a screen can't get around it.

The 35 shared records in registers/DATA-CONTRACTS.csv are kept here too. Their source name is the record's name in small letters
with dashes ('Need line' is need-line), and the view rec_need_line shows them as columns."""
import re, secrets
from psycopg.types.json import Jsonb
from . import schema, db

FIELDS = {re.sub(r"[^a-z0-9]+", "-", rec.lower()).strip("-"): {f["field"] for f in fields} for rec, fields in schema.contracts().items()}

class NotInContract(ValueError):
    pass

def new_key(source, patient=None):
    return f"{source}-{patient + '-' if patient else ''}{secrets.token_hex(5)}"

def put(c, source, key, body, patient=None, branch=None, why=None, batch=None):
    """Adds what's new about one record. Fields left out keep what they had. Returns the record's key.

    c is an open connection from k.seen() or db.as_person(), so the person is already known to the database."""
    extra = set(body) - FIELDS[source] if source in FIELDS else ()
    if extra:
        raise NotInContract(f"{source} has no field called {', '.join(sorted(extra))}. See registers/DATA-CONTRACTS.csv")
    key = key or new_key(source, patient)
    if patient and not branch:
        r = c.execute("select branch from part where patient_id = %s and branch is not null limit 1", (patient,)).fetchone(); branch = r and r["branch"]
    if batch is None:
        batch = c.execute("insert into batch(name, added_by, typed_by, records, parts) values (%s, current_setting('faith.person'), coalesce(nullif(current_setting('faith.typed_by', true), ''), current_setting('faith.person')), 1, 1) returning batch_id",
                          ((why or f"Added {source}")[:200],)).fetchone()["batch_id"]
    c.execute("insert into part(source, record_key, patient_id, branch, known_at, body, batch_id) select %s, %s, %s, %s, now_at, %s, %s from agency_clock",
              (source, key, patient, branch or None, Jsonb({k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in body.items()}), batch))
    return key

def get(c, source, key):
    """One record as it stands now, or None."""
    r = c.execute("select body from record where source = %s and record_key = %s", (source, key)).fetchone()
    return r and r["body"]

def find(c, source, patient=None, **same):
    """Every record of one kind that this person may see. same: fields that must match, as text."""
    sql, v = "select record_key key, patient_id patient, branch, first_known, last_known, body from record where source = %s", [source]
    if patient:
        # "record" takes max(patient_id) over all visible parts. Narrow the
        # source keys first so a single chart needn't merge the whole agency.
        # Still merge every visible part of those keys and check the final ID.
        sql += """ and record_key = any(array(
                       select record_key from part where patient_id = %s and source = %s
                   )) and patient_id = %s"""
        v += [patient, source, patient]
    for k, x in same.items(): sql += " and body->>%s = %s"; v += [k, x]
    return c.execute(sql + " order by first_known, record_key", v).fetchall()

def history(c, source, key):
    """Each part of one record in the order it was added, with who added it."""
    return c.execute("""select x.part_id, x.known_at, x.body, b.added_by, b.typed_by, b.added_at, p.name from part x join batch b using (batch_id) left join person p on p.person_id = b.added_by
        where x.source = %s and x.record_key = %s order by x.known_at, x.part_id""", (source, key)).fetchall()

def worked(c, kind, patient=None, key=None):
    """What the engine worked out for today, that this person may see."""
    sql, v = "select record_key key, patient_id patient, branch, body from worked_out where source = %s", [kind]
    if patient: sql += " and patient_id = %s"; v.append(patient)
    if key: sql += " and record_key = %s"; v.append(key)
    return c.execute(sql + " order by record_key", v).fetchall()
