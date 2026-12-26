"""One settings file for each agency, kept outside the repository. One running copy of the app serves one agency (HH-718)."""
import json, os, re, secrets

HOME = os.environ.get("FAITH_HOME", os.path.expanduser("~/.faith"))

def path(slug):
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,30}", slug or ""):
        raise ValueError("An agency's short name is lowercase letters, numbers and underscores")
    return os.path.join(HOME, slug + ".json")

def load(slug=None):
    with open(path(slug or os.environ["FAITH_AGENCY"]), encoding="utf-8") as h:
        return json.load(h)

def create(slug, name, host="127.0.0.1", port=5432):
    os.makedirs(HOME, mode=0o700, exist_ok=True)
    s = dict(slug=slug, name=name, host=host, port=port, db=f"faith_{slug}", owner=f"faith_{slug}_owner", app=f"faith_{slug}_app",
             owner_password=secrets.token_urlsafe(24), app_password=secrets.token_urlsafe(24), session_key=secrets.token_urlsafe(32))
    save(s)
    return s

def save(s):
    fd = os.open(path(s["slug"]), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as h:
        json.dump(s, h, indent=1)
