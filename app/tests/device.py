"""A clinician's device, for the tests. It keeps what was entered, sorts it with the same core the phone runs, and syncs when it's told to."""
import itertools
from faith import adapt, field

class Device:
    def __init__(self, person, name="phone"): self.p, self.name, self.n, self.out, self.pack = person, name, itertools.count(1), [], None; self.refresh()
    def refresh(self): self.pack = self.p.c.get("/field/api/pack").get_json(); self.v = {v["id"]: v for v in self.pack["visits"]}; return self
    def at(self, m): return f"{self.pack['now'][:11]}{9 + m // 60:02}:{m % 60:02}:00"
    def add(self, what, on, m=0, uid=None, **body): uid = uid or f"{self.name}-{what}-{on}-{next(self.n):04}"; self.out.append(dict(uid=uid, kind=what, visit=on, at=self.at(m), body=body)); return uid
    def sync(self, again=False):
        r = self.p.c.post("/field/api/sync", json=dict(device=self.name, batch=self.out), headers={"X-Csrf": self.p.csrf}).get_json()["got"]; self.last = {x["uid"]: x for x in r}
        if not again: self.out = [e for e in self.out if self.last[e["uid"]]["state"] in ("refused", "later")]
        return r
    def text(self, visit, *lines, m=1, how="type"): return [dict(n=i + 1, uid=self.add("entry", visit, m + i, text=t, how=how), at=self.at(m + i), text=t) for i, t in enumerate(lines)]
    def note(self, visit, entries, base=None, m=30, **say):
        """Opens every section, answers the empty ones, and gives back the version's number and what the device made of it."""
        ask = self.v[visit]["ask"]; d = adapt.draft(entries, say, ask); say = dict(say, opened={s["section"]: self.at(m) for s in d["sections"]} if "opened" not in say else say["opened"]); d = adapt.draft(entries, say, ask)
        uid = self.add("version", visit, m, entries=[dict(n=e["n"], uid=e["uid"]) for e in entries], changes_from=base, decided=say); return uid, d
    def sign(self, visit, uid, d, m=40): return self.add("sign", visit, m, version=uid, checksum=field.checksum(d["lines"]))
GOOD = dict(SN=["Blood pressure 138/76, pulse 82, breathing 18, temperature 98.2, oxygen 95%", "Lungs clear. No swelling in the legs. Pain 2 of 10", "Taught the low salt meal plan. She could say back all three points. Changed the dressing on the right heel", "Better than last visit. Next visit: check the heel again", "Patient signed"],
    PT=["Blood pressure 128/72, pulse 78, breathing 16, temperature 98.0, oxygen 97%", "Walked 120 feet with standby help, 90 feet last week", "Worked on stairs with one rail and corrected the step pattern. Tolerated 30 minutes with two rests", "Progress toward the goal since the last visit. Next: add the porch step", "Patient signed"])
