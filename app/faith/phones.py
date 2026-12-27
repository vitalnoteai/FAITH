"""Two stand-in phone companies behind one small connector: send this, tell me what happened, hand me what came in (specs/20, HH-609).
Nothing here reaches a real phone, and there's nowhere in this file to put a company's key or a real number.

A practice sheet says what's broken today: a company that's down, a patient's phone that's off, somebody on call who won't pick up.
The founder sets it on the practice page. FAITH never reads that sheet to decide anything. It only sees what comes back, the way it would for real."""
from psycopg.types.json import Jsonb

COMPANIES = ("Marlow Phone (made up)", "Second Line (made up)")          # the second carries whatever a patient's safety rests on when the first is down
def practice(c): return c.execute("select body from practice").fetchone()["body"]

def number(c, pid):
    """What the company knows about the line, which registration may have wrong."""
    r = c.execute("select body from record where source = 'phone-number-checks' and patient_id = %s order by body->>'checked' desc limit 1", (pid,)).fetchone(); p = c.execute("select body from record where source = 'patients' and record_key = %s", (pid,)).fetchone()
    return (r["body"]["kind"] if r else (p["body"].get("phone_kind") if p else None)), bool(r and r["body"].get("changed_hands"))

def send(c, key, way, pid=None, staff=None, only=None):
    """Hands one message to a company under its own key, so trying again can't send it twice. Returns what came back, or None when every company was down.
    way: text or voice. A text to a landline is taken and never lands. That's how it goes wrong for real."""
    p = practice(c); up = [x for x in COMPANIES if x not in p.get("down", []) and (not only or x == only)]
    had = c.execute("select service, body, at_clock from outside where service = any(%s) and key = %s", (list(COMPANIES), key)).fetchone()          # it may have gone with the other company before that one went down
    if had: return dict(company=had["service"], receipt=had["body"]["receipt"], fresh=False, **landed(c, p, way, pid, staff))
    if not up: return None
    company = up[0]; r = c.execute("select * from outside_once(%s, %s, %s)", (company, key, Jsonb(dict(way=way, receipt=f"{'A' if company == COMPANIES[0] else 'B'}-{abs(hash_of(key)) % 10**8:08d}")))).fetchone()
    return dict(company=company, receipt=r["got"]["receipt"], fresh=r["fresh"], **landed(c, p, way, pid, staff))

def hash_of(t):
    import hashlib; return int(hashlib.sha256(t.encode()).hexdigest()[:12], 16)

def landed(c, p, way, pid, staff):
    """Whether it got there, and what the company says about it when it didn't."""
    if staff and way == "push": return dict(landed=staff not in p.get("off", []), picked_up=False, why="Their phone is off" if staff in p.get("off", []) else None)
    if staff: return dict(landed=staff not in p.get("silent", []), picked_up=staff not in p.get("silent", []), why="Nobody picked up" if staff in p.get("silent", []) else None)
    kind, _ = number(c, pid)
    if pid in p.get("off", []): return dict(landed=False if way == "voice" else None, picked_up=False, why="The phone is off" if way == "voice" else None)          # a text to a phone that's off has no answer yet
    if way == "text" and kind == "Landline": return dict(landed=False, picked_up=False, why="The company says it's a landline, so a text can't land there")
    return dict(landed=True, picked_up=way == "voice", why=None)
