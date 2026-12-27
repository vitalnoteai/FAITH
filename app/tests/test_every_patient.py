"""Every page that hangs off a patient opens, for many patients and on more than one day.

test_every_button.py opens one page of each kind. That let a page stay broken from step 6 to step 10, because it only broke for a patient whose next plan of care
was written and not signed yet. This one takes patients spread over the whole list, so each kind of page is opened in many different states.

    FAITH_EVERY=1 python3 -m pytest tests/test_every_patient.py      all 1,000, which takes hours
# parallel: 2"""
import os, re, traceback
from collections import deque
import pytest
from faith import db

EVERY = int(os.environ.get("FAITH_EVERY", "40"))
shape = lambda u: re.sub(r"[A-Z]{2,4}-[\w:.-]+|\d{4}-\d\d-\d\d|visit-[\w-]+|\d+", "#", u.split("?")[0])

def breaks(p, pid, most=80):
    """Follows every link that names this patient, one of each kind. Returns the pages that broke, and how many opened."""
    seen, todo, bad, n = set(), deque([f"/patients/{pid}"]), [], 0
    while todo and n < most:
        u = todo.popleft(); n += 1
        try: r = p.c.get(u)
        except Exception as e: f = [x for x in traceback.extract_tb(e.__traceback__) if f"{os.sep}faith{os.sep}" in x.filename][-1]; bad.append(f"{u}: {type(e).__name__} {e} at {os.path.basename(f.filename)}:{f.lineno}"); continue
        if r.status_code >= 500: bad.append(f"{u}: {r.status_code}"); continue
        links = [re.sub(r"^https?://[^/]+", "", r.headers["Location"])] if r.status_code in (301, 302, 303) else re.findall(r'href="([^"#]+)', r.get_data(as_text=True)) if "text/html" in r.content_type else []
        for l in links:
            l = l.replace("&amp;", "&")
            if pid in l and l.startswith("/") and shape(l) not in seen: seen.add(shape(l)); todo.append(l)
    return bad, n

@pytest.mark.parametrize("day, time, start", [("2026-06-15", "23:59", 1), ("2026-02-10", "09:00", 11)])
def test_every_page_about_a_patient_opens(a, cody, monkeypatch, day, time, start):
    cody.post("/clock", day=day, time=time); app = cody.c.application; monkeypatch.setitem(app.config, "PROPAGATE_EXCEPTIONS", True); cody.get("/more")
    with db.connect(a, "owner") as c: l = [r["p"] for r in c.execute("select distinct patient_id p from part where source = 'patients' and known_at <= (select now_at from agency_clock) order by 1")]
    step = max(1, len(l) * EVERY // 1000); l = l[start % step::step]; bad, n = [], 0          # as many patients on an early day, when fewer had come in
    for pid in l: b, m = breaks(cody, pid); bad += b; n += m
    print(day, len(l), "patients", n, "pages"); assert len(l) >= 20 and n > 20 * len(l) and not bad, "\n".join(bad[:30])
