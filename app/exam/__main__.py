"""python3 -m exam check|read|take|run|open|finish. exam.py says what each one does, and README.md is for the people who write the cases."""
import sys
from . import cases, exam
from .cases import Wrong

def main(a):
    if not a or a[0] not in ("check", "read", "take", "run", "open", "finish"): raise Wrong(exam.__doc__)
    what, rest = a[0], a[1:]
    if len(rest) != (2 if what == "take" else 1): raise Wrong(exam.__doc__)
    if what in ("check", "read", "take"):
        if what != "take" and (t := exam.trouble()): print(t + ".\n")          # reading cases needs nothing that's on file, so these two still work
        try:
            with open(rest[-1], "rb") as h: data = h.read()
        except OSError as e: raise Wrong(f"That file can't be opened: {e.strerror}")
        if what == "read":
            fine, bad, _ = exam.check(data); staff = cases.Staff()
            for r in fine: print(f"\n{r['case_id']}. " + cases.heard(r, staff)[0][2] + "."); [print(f"   {d} {t or '     '}  {w}.") for d, t, w in cases.heard(r, staff)[1:]]
            for who, why in bad: print(f"\n{who} can't be read: {why}.")
            return bool(bad)
        fine, bad, notes = exam.check(data) if what == "check" else exam.take(rest[0], data)
        for who, why in bad: print(f"{who}: {why}")
        print(f"{len(fine)} cases can be read" + (f" and {len(bad)} can't, so none were kept" if bad and what == "take" else f", and {len(bad)} can't" if bad else "") + "."); [print("  " + n + ".") for n in notes]; return bool(bad)
    if what == "run": s = exam.run(rest[0]); print(f"FAITH worked {len(s)} cases and said something about {sum(bool(x['says']) for x in s)}. What it said is sealed."); return 0
    if what == "open":
        for x in exam.opened(rest[0]):
            print(f"\n{x['q']['case_id']}, by {x['q']['written_by_license']}. The writer says: " + (x["a"]["what_is_wrong"] + (" Missing it would be unsafe." if x["unsafe"] else "") if x["wrong"] else "Nothing is wrong."))
            for i, l in enumerate(x["said"]["says"]): print(f"   {i + 1}. {l['what']}")
        return 0
    r = exam.finish(rest[0]); print(f"{r['caught']} of {r['something_wrong']} caught, {r['missed']} missed, {r['false_alarms']} false alarms. {r['left_alone']} of {r['nothing_wrong']} clean cases left alone" + (f", and {r['flag_was_true']} flagged with something somebody says is true" if int(r["flag_was_true"]) else "") + "." + ("" if r["counts_for_a_release"] == "yes" else f" It doesn't count for a release: {r['why_not']}.")); return 0

if __name__ == "__main__":
    try: sys.exit(main(sys.argv[1:]))
    except Wrong as e: print(e); sys.exit(1)
