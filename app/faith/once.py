"""One press does one thing, even when the answer never gets back.

Every form that changes something carries a number of its own, made with the page. The first time that number comes in, FAITH does the work and
keeps what it said. If the same form comes in again, from a second press, a reload or somebody trying again after the line dropped, nothing is
done twice: they get the first answer, and it says so. When FAITH can't tell how the first one ended, it says that too and never guesses."""
import re, time
from flask import g, jsonify, request
from . import db

KEY = re.compile(r"[A-Za-z0-9_-]{12,40}"); WAIT = 8          # seconds a second press waits for the first one's answer
def eyes(k): return db.as_person(k.s, g.me["person_id"], g.me["signed_in"])

def look(k, key):
    with eyes(k) as c: return c.execute("select key, path, state, said, went_to, at, ended_at, clock_at from did_once where key = %s", (key,)).fetchone()

def routes(app, k):
    @app.before_request
    def seen_before():
        key = request.form.get("once", "") if request.method == "POST" and g.get("me") else ""
        if not KEY.fullmatch(key): return
        with eyes(k) as c:
            mine = c.execute("insert into did_once(key, person_id, path, words, clock_at) select %s, %s, %s, %s, now_at from agency_clock on conflict do nothing returning key", (key, g.me["person_id"], request.path[:300], " ".join(request.form.get("once_words", "").split())[:60] or None)).fetchone() or c.execute("update did_once set state = 'working', at = clock_timestamp(), ended_at = null where key = %s and path = %s and state = 'no' returning key", (key, request.path[:300])).fetchone()          # turned down before, so it may be tried again
        if mine: g.once = key; return
        was, till = look(k, key), time.time() + WAIT
        if not was: return          # somebody else's page, still open after the founder changed who he is. The form's own checks decide
        while was["state"] == "working" and time.time() < till: time.sleep(.2); was = look(k, key)
        if was["path"] != request.path[:300]: return
        if was["state"] == "no": return seen_before()          # the first one was turned down while this one waited, so this one may try
        with eyes(k) as c: k.note(c, "read", "The same form again", None, first=was["at"].isoformat()[:19], state=was["state"])
        if was["state"] == "done": return k.back("That already went through, so nothing was done twice. " + (was["said"] or ""), to=was["went_to"], did=key)
        return k.back("The first press is still being worked on. Don't send it again. Open Recovery to see how it ended." if was["state"] == "working" else "FAITH can't tell if the first press finished. Look for what you were doing before you do it again.")

    @app.after_request
    def keep_the_answer(r):
        key = g.pop("once", None)
        if not key: return r
        if g.get("me"):
            # A one-time password is shown in a 200 response. Replaying the form must
            # return to the account page, never generate a second password.
            completed = g.get("completed_at") if r.status_code == 200 else None
            state = "broke" if r.status_code >= 500 else "done" if completed or r.status_code in (301, 302, 303) and not g.get("again") else "no"          # a page that comes straight back changed nothing for good, so it may be asked for again
            with eyes(k) as c: c.execute("update did_once set state = %s, code = %s, said = %s, went_to = %s, ended_at = clock_timestamp() where key = %s", (state, r.status_code, (g.get("said") or "")[:300], (completed or r.location or "")[:300] or None, key))
        r.set_cookie("faith_did", ".".join([key, *(request.cookies.get("faith_did") or "").split(".")[:4]]), max_age=600, samesite="Strict"); return r

    @app.get("/receipt/<key>")
    def receipt(key):
        """What came of one press, for a page whose answer never got back to it."""
        was = look(k, key) if KEY.fullmatch(key) else None; r = jsonify(dict(state=was["state"], said=was["said"], at=f"{was['clock_at']:%-I:%M %p}") if was else dict(state="never came"))
        r.headers["Cache-Control"] = "no-store"; return r
