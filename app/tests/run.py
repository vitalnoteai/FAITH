"""Runs every test, several at a time:  python3 tests/run.py [-j 4] [test_step1.py ...] [-- extra pytest words]
Each worker gets its own copy of the made-up agency, because the tests move the clock. FAITH_B names the second agency, which
only needs to exist. A file that says '# parallel: 3' near its top is split three ways. One that says '# last: why'
runs after the others, because it leaves something behind."""
import json, os, re, subprocess, sys, threading, time
from queue import Queue, Empty
HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.dirname(HERE); sys.path.insert(0, APP)

def last_said(files, out):
    """What each whole file said last, kept outside the repository, so the page about a batch can show it."""
    from datetime import datetime
    from faith import settings
    p = os.path.join(settings.HOME, "last-tests.json"); n = lambda f, w: sum(int(m) for _, name, t in out if name.startswith(f"tests/{f}") for m in re.findall(rf"(\d+) {w}", t)[-1:])
    try: was = json.load(open(p))
    except (OSError, ValueError): was = {}
    was.update({f: dict(passed=n(f, "passed"), failed=n(f, "failed") + n(f, "error"), at=datetime.now().isoformat(timespec="minutes")) for f in files}); json.dump(was, open(p, "w"), indent=1)

def main():
    a = sys.argv[1:]; extra = a[a.index("--") + 1:] if "--" in a else []; a = a[:a.index("--")] if "--" in a else a
    n = int(a.pop(a.index("-j") + 1)) if "-j" in a else 4; files = [x for x in a if x != "-j" and "::" not in x] or ([] if any("::" in x for x in a) else sorted(f for f in os.listdir(HERE) if f.startswith("test_") and f.endswith(".py")))
    q, out, t0 = Queue(), [], time.time(); units = []
    for f in files:
        text = open(os.path.join(HERE, f)).read(); ways = int((re.search(r"# parallel: (\d+)", text[:600]) or [0, 1])[1]); names = re.findall(r"^def (test_\w+)", text, re.M)
        units += [[f"tests/{f}::{x}" for x in names[i::ways]] for i in range(min(ways, len(names)))] if ways > 1 else [[f"tests/{f}"]]
    units += [[f"tests/{x}"] for x in a if "::" in x]
    units.sort(key=lambda u: "# last:" in open(os.path.join(APP, u[0].split("::")[0]), encoding="utf-8").read()[:600])
    for u in units: q.put(u)
    def work(i):
        slug = f"t{os.getpid() % 10000}_{i}"; env = dict(os.environ, FAITH_A=slug, FAITH_HTTP="1", PYTHONDONTWRITEBYTECODE="1")
        made = subprocess.run([sys.executable, "-m", "faith.cli", "create", slug, "Test A", "../data/made-up-agency"], cwd=APP, env=env, capture_output=True, text=True)
        if made.returncode: out.append((1, "create", made.stderr[-1500:])); subprocess.run([sys.executable, "-m", "faith.cli", "drop", slug], cwd=APP, env=env, capture_output=True); return
        try:
            while True:
                u = q.get_nowait(); t = time.time(); r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "--durations=4", *u, *extra], cwd=APP, env=env, capture_output=True, text=True)
                out.append((r.returncode, u[0] + (f" and {len(u) - 1} more" if len(u) > 1 else ""), r.stdout[-6000:] + r.stderr[-1500:])); print(f"{'ok  ' if not r.returncode else 'FAIL'} {time.time() - t:5.0f}s  {out[-1][1]}  {r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''}  {' '.join(f'{a}s {b}' for a, b in re.findall(r'^([0-9.]+)s call +\S+::(\w+)', r.stdout, re.M) if float(a) > 8)}", flush=True)
                if r.returncode: print(out[-1][2], flush=True)          # say why right away, and not hours later
        except Empty: pass
        finally: subprocess.run([sys.executable, "-m", "faith.cli", "drop", slug], cwd=APP, env=env, capture_output=True)
    ts = [threading.Thread(target=work, args=(i,)) for i in range(min(n, len(units)))]; [t.start() for t in ts]; [t.join() for t in ts]
    bad = [x for x in out if x[0]]; [print(f"\n==== {name}\n{text}" if name == "create" else f"\n==== {name}  see above") for _, name, text in bad]
    last_said(files, out)
    passed = sum(int(m[1]) for _, _, t in out if (m := re.search(r"(\d+) passed", t))); print(f"\n{passed} passed, {len(bad)} groups with failures, {time.time() - t0:.0f} seconds"); sys.exit(bool(bad))
main()
