"""One settings file for each agency, kept outside the repository. One running copy of the app serves one agency (HH-718)."""
import glob, json, os, re, secrets

HOME = os.environ.get("FAITH_HOME", os.path.expanduser("~/.faith"))

def path(slug):
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,30}", slug or ""):
        raise ValueError("An agency's short name is 2 to 31 lowercase letters, numbers and underscores, and starts with a letter. Like quillfeather")
    return os.path.join(HOME, slug + ".json")

def load(slug=None):
    with open(path(slug or os.environ["FAITH_AGENCY"]), encoding="utf-8") as h:
        return json.load(h)

def create(slug, name, host="127.0.0.1", port=5432, **more):
    """copy: a number of its own for this copy of FAITH. A phone remembers it, so it can tell this copy from one that was cleared."""
    os.makedirs(HOME, mode=0o700, exist_ok=True)
    s = dict(more, slug=slug, name=name, host=host, port=port, copy=secrets.token_urlsafe(12), db=f"faith_{slug}", owner=f"faith_{slug}_owner", app=f"faith_{slug}_app",
             owner_password=secrets.token_urlsafe(24), app_password=secrets.token_urlsafe(24), session_key=secrets.token_urlsafe(32))
    save(s)
    return s

def swept(p):
    """A save that was stopped partway leaves a file with passwords in it. The next save takes it away, once whoever was writing it is gone."""
    for f in glob.glob(glob.escape(p) + ".*.new"):
        try: os.kill(int(f[len(p) + 1:].split(".")[0]), 0)
        except (ProcessLookupError, ValueError): os.path.exists(f) and os.remove(f)
        except PermissionError: pass
def save(s):
    """All of it or none of it. This file is the only place an agency's logins are, so it can't be left half written."""
    p = path(s["slug"]); swept(p); new = f"{p}.{os.getpid()}.{secrets.token_hex(4)}.new"; fd = os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as h:
        json.dump(s, h, indent=1); h.flush(); os.fsync(h.fileno())
    os.replace(new, p)
