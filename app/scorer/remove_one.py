"""Takes one rule out on purpose and scores what's left (HH-715). That kind's score has to drop, and no other kind may change.

    python3 scorer/remove_one.py AGENCY

The rule comes out of a copy of the code in a temporary folder, never out of FAITH itself. It runs scorer/score.py and reads the counts it prints, so it never opens the key."""
import os, re, shutil, subprocess, sys, tempfile
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES = [("unsigned_note_on_claim", "claims.py", 'yield item(p, "unsigned_note_on_claim"', 'if 0: yield item(p, "unsigned_note_on_claim"'), ("note_copied_forward", "visits.py", 'yield item(p, "note_copied_forward"', 'if 0: yield item(p, "note_copied_forward"'),
    ("visits_past_approval", "between.py", 'if over: yield item(p, "visits_past_approval"', 'if 0: yield item(p, "visits_past_approval"'), ("notice_late", "windows.py", 'b.row(f"notice-of-admission:', 'if 0: b.row(f"notice-of-admission:')]

def counts(app, agency):
    r = subprocess.run([sys.executable, "scorer/score.py", "flags", agency], cwd=app, capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-1500:])
    return {m[1]: tuple(map(int, m[2].split())) for m in re.finditer(r"^(\w+) +((?:\d+ +){4}\d*)", r.stdout, re.M)}

def main(agency):
    was = counts(APP, agency); good = True; print(f"With every rule in: {sum(x[1] for x in was.values() if len(x) > 3)} caught\n")
    for kind, f, old, new in RULES:
        with tempfile.TemporaryDirectory() as t:
            root = os.path.join(t, "app"); shutil.copytree(APP, root, ignore=shutil.ignore_patterns("__pycache__")); os.symlink(os.path.realpath(os.path.join(APP, "..", "data")), os.path.join(t, "data"))
            for d in ("docs", "registers", "discovery", "specs"): os.symlink(os.path.realpath(os.path.join(APP, "..", d)), os.path.join(t, d))
            p = os.path.join(root, "faith", "engine", f); s = open(p, encoding="utf-8").read()
            if s.count(old) != 1: sys.exit(f"The rule for {kind} isn't where it was")
            open(p, "w", encoding="utf-8").write(s.replace(old, new)); now = counts(root, agency)
        moved = sorted(k for k in was if now.get(k) != was[k]); ok = moved == [kind] and now[kind][1] < was[kind][1]; good &= ok
        print(f"{'ok ' if ok else 'NO '} without {kind}: caught {was[kind][1]} before and {now.get(kind, (0, 0))[1]} after. {'No other kind changed' if moved == [kind] else 'Also changed: ' + ', '.join(k for k in moved if k != kind)}", flush=True)
    sys.exit(not good)
if __name__ == "__main__": main(sys.argv[1])
