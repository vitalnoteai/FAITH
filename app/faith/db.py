import psycopg
from psycopg.rows import dict_row
from contextlib import contextmanager

def connect(s, who="app", **kw):
    return psycopg.connect(host=s["host"], port=s["port"], dbname=s["db"], user=s[who], password=s[who + "_password"], row_factory=dict_row, options="-c jit=off", **kw)          # compiling a query took ten times as long as running it

@contextmanager
def as_person(s, person_id, typed_by=None, *, snapshot=False):
    """One transaction, seen through one person's eyes. typed_by is who's really at the keyboard when Cody works as someone else."""
    with connect(s) as c:
        if snapshot:
            c.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        c.execute("select set_config('faith.person', %s, true), set_config('faith.typed_by', %s, true)", (person_id, typed_by or person_id))
        yield c

def log(c, person, did, what, patient=None, acts_as=None, **detail):
    c.execute("insert into log(clock_at, person_id, acts_as, did, what, patient_id, detail) select now_at, %s, %s, %s, %s, %s, %s from agency_clock",
              (person, acts_as, did, what, patient, psycopg.types.json.Jsonb(detail) if detail else None))
