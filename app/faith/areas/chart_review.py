"""Read-only founder rehearsal. Source files and answers never become agency records."""
import threading

from flask import g, make_response, request
from casework import checkpoints, review
from casework.wording import Wrong

from ..ui import desk as d
from ..ui.html import el

HERE = "/practice/review"
LIMIT = 8 * 1024 * 1024
busy = threading.Lock()


def batch(questions, records):
    if len(questions) + len(records) > LIMIT:
        raise Wrong("Keep the two practice files under 8 MB combined.")
    charts = checkpoints.read(questions, records)
    if len(charts) > 100 or sum(len(c["source_events"]) for _, c in charts) > 5000:
        raise Wrong("Review at most 100 charts and 5,000 source events together.")
    answers = review.answer([row for _, row in charts])
    return [dict(a, patient_id=pid) for (pid, _), a in zip(charts, answers, strict=True)]


def result(charts):
    def priority(chart):
        kinds = {x["kind"] for x in chart["says"]}
        if "chart-emergency" in kinds: return 0
        if chart["couldnt"] or "chart-urgent" in kinds: return 1
        return 2 if kinds else 3

    def issue(x):
        label = "Confirm the handoff" if x["kind"] == "chart-emergency" else x["who"] or "Assign a reviewer"
        status = d.tag("Missing proof", "warn") if x.get("evidence") == "unverified" else ""
        return el("div", d.stack(d.row(el("b", label), status), el("div", x["what"]),
                    d.sub("Responsible", x["who"] or "Unassigned") if x["kind"] == "chart-emergency" else "",
                    d.sub("Due", x["due"]) if x.get("due") else "",
                    d.sub("To close", x["closes"] or "Review this item"),
                    d.sub("Evidence", ", ".join(x["sources"])) if x.get("sources") else ""),
                  data_action=x["kind"], cls="pbody")

    def patient(chart):
        items = chart["says"]
        count = len(items)
        problem = chart["couldnt"]
        desc = f"{count} open" if count else "No open items"
        if problem: desc = "Incomplete review"
        if priority(chart) == 0: desc = "Immediate handoff"
        return el("details", el("summary", el("b", chart["patient_id"]), "  /  ", chart["case_id"],
                  "  /  ", chart["as_of"], "  ", d.tag(desc, ["red", "warn", "cyan", "mute"][priority(chart)]),
                  style="cursor:pointer;padding:12px 0"),
                  d.note("Checks still pending", ", ".join(problem), "warn") if problem else "",
                  [issue(x) for x in items], data_chart=chart["patient_id"], open=priority(chart) == 0)

    actions = sum(len(c["says"]) for c in charts)
    affected = sum(bool(c["says"]) for c in charts)
    incomplete = sum(bool(c["couldnt"]) for c in charts)
    summary = f"{len(charts)} reviewed  /  {affected} with actions  /  {actions} open items  /  {incomplete} incomplete"
    rows = sorted(charts, key=priority)
    return d.stack(d.note(summary, "Open a chart to see the source, owner and next step. These results are temporary. Nothing has been sent or assigned in the agency.", "warn" if incomplete else "cyan"),
                   d.panel("Review first", d.stack([patient(c) for c in rows if priority(c) < 3])) if affected or incomplete else "",
                   d.panel("No open items returned", d.stack([patient(c) for c in rows if priority(c) == 3])) if any(priority(c) == 3 for c in rows) else "")


def routes(app, k):
    def render(body, code=200):
        response = make_response(k.desk("PRC", body, title="Review synthetic charts",
            actions=[d.btn("Practice agency", "/practice"), d.btn("New review", HERE)], code=code))
        response.headers["Cache-Control"] = "no-store"
        return response

    def form(error=None):
        def upload(name, label, accept):
            return el("label", el("span", label),
                      el("input", type="file", name=name, accept=accept, required=name == "charts"), cls="ask")
        return render(d.stack(d.note("Check the input", error, "warn") if error else "",
            d.panel("Practice files", d.form(HERE,
                d.txt("Use made-up patients only. Review up to 100 at a time. The agency clock and saved charts stay unchanged."),
                upload("charts", "Practice table (.csv or .tsv)", ".csv,.tsv"),
                upload("events", "Checkpoint records (.jsonl or .json)", ".jsonl,.json"),
                d.txt("Include both files unless the table has a source_events column. Leave later history out of this review."),
                el("label", el("input", type="checkbox", name="synthetic", value="yes", required=True),
                   " These are fictional records with blank answer fields."),
                save="Review charts", enctype="multipart/form-data")),
            d.note("What happens next", "FAITH matches each face sheet to its source records at review time. The results show what needs attention, who owns it and how to close it.")), 400 if error else 200)

    @app.get(HERE)
    def synthetic_review():
        if g.me["real_role"] != "Founder" or not k.may_open("PRC"):
            return k.refuse("Review synthetic charts")
        return form()

    @k.change(HERE, only={"Founder"})
    def review_charts():
        if g.me["real_role"] != "Founder": return k.refuse("Review synthetic charts")
        if request.form.get("synthetic") != "yes":
            return form("Confirm that these are fictional charts.")
        if not busy.acquire(blocking=False):
            return form("Another review is running. Please try again when it finishes.")
        try:
            def read(name):
                files = request.files.getlist(name)
                if len(files) > 1: raise Wrong("Use one file per field.")
                return files[0].read(LIMIT + 1) if files else b""
            try:
                charts = batch(read("charts"), read("events"))
                body = result(charts)
            except Wrong as exc:
                return form(str(exc))
            except (ValueError, TypeError, AttributeError, KeyError, IndexError, OverflowError, RecursionError):
                return form("Check the dates, required fields and event format. No charts were saved.")
            with k.seen() as c:
                k.note(c, "read", "Reviewed synthetic charts", count=len(charts))
            return render(body)
        finally:
            busy.release()
