"""Every AI call goes through here, so its cost is counted before it's made (HH-719). Step 1 makes no AI calls."""
from datetime import date
from . import db

class Stopped(Exception):
    pass

def call(s, person, what_for, model, cost, make, month=None):
    """cost is the most this call can cost. make() runs only if the month has room for it."""
    with db.as_person(s, person) as c:
        answer = c.execute("select ai_spend(%s, %s, %s::numeric, %s) r", (what_for, model, cost, month or date.today().strftime("%Y-%m"))).fetchone()["r"]
        db.log(c, person, "AI call" if answer == "made" else "refused", what_for, cost=float(cost), model=model)
    if answer != "made":
        raise Stopped("AI practice runs have stopped for this month")
    return make()
