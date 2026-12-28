"""Password rules shared by the setup, first sign-in and account pages."""
from werkzeug.security import check_password_hash


def why_not(p, pw, again):
    """Return a displayable reason for rejecting a password, or None."""
    if pw != again:
        return "The two don't match."
    if len(pw) < 12 or not pw.strip():
        return "Use at least 12 characters. A few words in a row work well."
    if len(pw) > 1024 or "\0" in pw:
        return "Use at most 1,024 characters and leave out null characters."
    lower = pw.casefold()
    if p["login"].casefold() in lower or any(w in lower for w in p["name"].casefold().split() if len(w) > 3):
        return "Pick one that isn't your name or your sign-in name."
    if p["password_hash"] and check_password_hash(p["password_hash"], pw):
        return "That's the first password. Pick one nobody else has seen." if p.get("first_until", True) else "Pick a different password from the one you use now."
    return None
