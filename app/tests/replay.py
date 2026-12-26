"""One patient at one moment, worked out from what had come in by then. Nothing is written, so a test can add what a story needs and look again."""
from datetime import datetime
from faith import db, engine
from faith.rules import library

class Replay:
    PICK = "select known_at, part_id, source, record_key, patient_id, branch, body from part where source <> 'chart-activity' and part_id not in (select part_id from set_aside) and patient_id "
    def __init__(self, a):
        self.a = a; engine.load(); self.mine = {}
        with db.connect(a, "owner") as c: self.lib = library.read(c); self.zone = c.execute("select now_at from agency_clock").fetchone()["now_at"].tzinfo; self.everyone = [tuple(r.values()) for r in c.execute(self.PICK + "is null order by known_at, part_id")]
    def of(self, pid):
        if pid not in self.mine:
            with db.connect(self.a, "owner") as c: self.mine[pid] = [tuple(r.values()) for r in c.execute(self.PICK + "= %s order by known_at, part_id", (pid,))]
        return self.mine[pid]
    def at(self, pid, when, extra=(), stopped=None):
        """when: '2026-05-25T09:30'. extra: [(when, source, key, body)] that a story adds. Gives back {source: {key: body}} for this patient."""
        t = lambda s: datetime.fromisoformat(s).replace(tzinfo=self.zone); now = t(when); rows = [r for r in self.everyone + self.of(pid) if r[0] <= now]; top = max(r[1] for r in rows); branch = next(r[5] for r in self.of(pid) if r[5])
        rows += [(t(k), top + i, s, key, pid, branch, b) for i, (k, s, key, b) in enumerate(extra, 1) if t(k) <= now]; rows.sort(key=lambda r: r[:2])
        made = engine.work(engine.build(iter(rows), now, self.lib, **(dict(stopped=t(stopped)) if stopped else {}))); assert not [r.body for r in made["not-worked-out"]], [r.body for r in made["not-worked-out"]]
        return {k: {r.key: r.body for r in l} for k, l in made.items()}
