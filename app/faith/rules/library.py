"""Reads the rule library and picks the version in force on the day something happened, never today's."""
import csv, json, os
from collections import defaultdict
from datetime import date
from functools import lru_cache
from types import SimpleNamespace
from .. import words
from .dates import add, day

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = {"limits": "limit", "visit-types": "visit type", "skilled-needs": "skilled need", "chart-sections": "chart section", "payer-rules": "payer rule"}

class NoRule(LookupError):
    """No version of this rule covers that day. FAITH says it can't tell, and never guesses."""

class Library:
    def __init__(self, items):
        self.items = items; self.by = defaultdict(list)
        for i in items: self.by[(i.kind, i.item_id)].append(i)
        for v in self.by.values(): v.sort(key=lambda i: (i.starts_on or date.min, i.version))
    def at(self, kind, item_id, on):
        """The version in force on that day."""
        on = day(on); found = [i for i in self.by.get((kind, item_id), ()) if (i.starts_on or date.min) <= on and (i.ends_on is None or on <= i.ends_on)]
        if not found: raise NoRule(f"No {kind} called {item_id} was in force on {on}")
        return found[-1]
    def all(self, kind, on):
        """Every item of one kind in force that day."""
        out = []
        for (k, i) in self.by:
            if k == kind:
                try: out.append(self.at(k, i, on))
                except NoRule: pass
        return out
    def limit(self, name, on): return self.at("limit", name, on)
    def due(self, name, start, on=None):
        """The last moment on time, by the rule in force when the clock started (or on the day given)."""
        r = self.limit(name, on or start); return add(start, r.data["amount"], r.data["unit"])
    def visit_type(self, code, on): return self.at("visit type", code, on)
    def need(self, code, on): return self.at("skilled need", code, on)
    def section(self, area, on): return self.at("chart section", area, on)
    def payer(self, payer_id, on): return self.at("payer rule", payer_id, on)

COLUMNS = "kind item_id version name says data starts_on ends_on source where_in_source exact_words read_on read_by approved_by added_by".split()

def seed():
    """The starting rows, from the CSV files here."""
    out = []
    for f, kind in KINDS.items():
        p = os.path.join(HERE, f + ".csv")
        if not os.path.exists(p): continue
        with open(p, encoding="utf-8", newline="") as h:
            for r in csv.DictReader(h):
                own = {k: (v or None) for k, v in r.items() if k in COLUMNS}
                extra = {k[5:]: _value(v) for k, v in r.items() if k.startswith("data.") and v not in (None, "")}
                out.append({**{c: None for c in COLUMNS}, **own, "kind": kind, "version": int(own.get("version") or 1), "data": extra})
    return out

def _value(v):
    try: return json.loads(v)
    except ValueError: return v

def read(c):
    """The whole library from the database."""
    rows = c.execute("select * from library order by library_id").fetchall(); words.VISIT.update({r["item_id"]: r["name"] for r in rows if r["kind"] == "visit type" and r["item_id"] not in words.VISIT})          # A visit type somebody added has its own name everywhere
    return Library([SimpleNamespace(**r) for r in rows])

@lru_cache
def starting():
    """The library as it ships, for code that runs with no database."""
    return Library([SimpleNamespace(**{**r, "library_id": n, "starts_on": r["starts_on"] and day(r["starts_on"]), "ends_on": r["ends_on"] and day(r["ends_on"])}) for n, r in enumerate(seed(), 1)])
