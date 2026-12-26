import psycopg
from psycopg.rows import dict_row
from contextlib import contextmanager

def connect(s, who="app", **kw):
    return psycopg.connect(host=s["host"], port=s["port"], dbname=s["db"], user=s[who], password=s[who + "_password"], row_factory=dict_row, **kw)

@contextmanager
def as_person(s, person_id):
    """One transaction, seen through one person's eyes."""
    with connect(s) as c:
        c.execute("select set_config('faith.person', %s, true)", (person_id,))
        yield c

def log(c, person, did, what, patient=None, acts_as=None, **detail):
    c.execute("insert into log(clock_at, person_id, acts_as, did, what, patient_id, detail) select now_at, %s, %s, %s, %s, %s, %s from agency_clock",
              (person, acts_as, did, what, patient, psycopg.types.json.Jsonb(detail) if detail else None))
