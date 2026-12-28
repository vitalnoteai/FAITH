"""Which screens exist, who may open them, and how they link to each other. Titles and paths come from the design (screens.json).
A tab or menu item shows only when its screen is built and this person's job allows it. The rest never arrives."""
import json, os, re
from urllib.parse import urlencode

ALL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "screens.json"), encoding="utf-8"))

TABS = [[(v[:4], v[5:]) for v in line.split("|")] for line in """CL01 Overview|CL03 Timeline|CL04 Care plan|CL06 Orders|CL15 Recertification|EV01 Nursing visit
EV01 Visit|EV02 Vital signs|EV03 Assessment|EV04 Narrative|EV05 Review & departure
CL08 Documentation|CL09 Chart review|CL10 Amendments|CL16 Wound history
CL05 OASIS|CL07 Medications|CL11 Corrections|CL12 Handoff|CL13 Transition
CL14 Admission|CL17 Return from hospital
OP01 Today|OP07 Assigned tasks|OP08 Escalations|OP09 Patients
OP02 Intake|OP03 Review|OP04 Registration|OP09 Patients
OP05 Schedule|OP06 Routing|OP10 Availability|CM01 Confirmations
CM01 Confirmations|CM02 Conversations|CM03 Consent|CM04 Callbacks|CM05 Changes|CM06 Team|CM07 Delivery
IN01 Patient summary|IN02 Evidence|IN03 Dependencies|IN04 Gaps|IN05 Discoveries|IN06 Scenarios|IN07 Data access
WF01 Library|WF02 Intake|WF03 Editor|WF04 Replay|WF05 Active procedure
ME01 Library|ME02 Definition|ME03 My workspace|ME04 Proposals
QA01 Programs|QA02 Receipts|QA03 Previews|QA04 Surveys|QA05 Benchmarks
QA06 Improvement|QA07 Reports|QA08 Complaints|QA01 Programs
RV01 Gaps|RV02 Deadlines|RV03 Authorizations|RV04 Pricing|RV05 Claims|RV06 Appeals
RV07 Reconciliation|RV08 Remittances|RV09 Reversals|RV10 Corrections|RV11 Balances|RV12 Aging
EX01 Overview|EX02 Referrals|EX03 Capacity|EX04 Workload|EX06 Forecast|EX07 Growth
AD01 Organization|AD02 Delegation|AD07 Sources|AD08 Permissions|AD10 Support|AD11 Incidents
AD03 Integrations|AD04 Connection|AD05 Identity|AD06 Reconciliation|AD09 Migration
AS02 Qualification|AS03 Recovery|AS04 Audit|AS05 Release
AC04 My profile|AC06 Agency setup|AD02 Access|AC05 Recovery
ST01 Queues|ST02 Search|ST03 Privacy|ST04 Validation|ST05 Release|ST06 Conflicts|ST07 Alerts|ST08 Recovery
RF01 Ten checks|RF02 Four voices|RF03 48-hour clock|RF04 Decision
CN01 Needs list|CN02 Skilled need|CN03 Function vs. plan
ADP1 Dictate|ADP2 Sections|ADP3 Questions|ADP4 Review
BD01 Partner|BD02 Promises|BD03 Overdue
BD04 Where work waits|BD05 Constraints|BD06 Results""".split("\n")]

CARE = [("CL02", "My day", "home"), ("OP05", "Schedule", "calendar"), ("OP09", "Patients", "users"), ("CL01", "Patient chart", "file"), ("EV01", "Active visit", "activity"), ("OP07", "Tasks", "check"), ("CM02", "Messages", "message")]
CARE2 = [("OP01", "Handoff", "layers"), ("ME01", "Measures", "chart"), ("IN01", "Intelligence", "grid")]
DESK = [("OP01", "Handoff", "home"), ("OP07", "Tasks", "check"), ("CM02", "Messages", "message"), ("EX01", "Leadership", "chart"), ("QA01", "Quality", "shield"), ("RV01", "Revenue", "money"), ("ME01", "Measures", "activity")]
DESK2 = [("IN01", "Intelligence", "grid"), ("WF01", "Workflows", "layers"), ("AD01", "Settings", "settings")]
FLOW = [("RF01", "Referral review", "clipboard"), ("CN01", "Patient needs", "heart"), ("ADP1", "ADAPT", "mic"), ("BD01", "Partners", "building"), ("BD04", "Agency flow", "chart")]
GROW = [("OP01", "Today", "home"), ("BD01", "Partners", "building"), ("RDY", "Referrals", "clipboard"), ("OPN", "Openings", "calendar"), ("PRF", "The week's five", "layers"), ("CM02", "Messages", "message")]          # business development opens none of the patient pages
GROW2 = [("EX01", "Leadership", "chart")]
AREA_ICON = {"RV": "money", "QA": "check", "AD": "settings", "AS": "shield", "WF": "layers", "EX": "chart", "AC": "user"}
# The button in the top bar that jumps to the related workflow screen
BRIDGE = {"OP02": ("RF01", "Review intake"), "OP03": ("RF01", "Ten checks"), "CL01": ("CN01", "Patient needs"), "CL04": ("CN03", "Function vs. plan"), "EV01": ("CN02", "Skilled need"), "EV04": ("ADP1", "Dictate with ADAPT"),
          "EV05": ("ADP4", "ADAPT review"), "EX01": ("BD04", "Bottlenecks"), "EX02": ("BD01", "Partner profile"), "EX07": ("BD02", "Promise review"), "OP01": ("BD04", "Agency flow"), "CL02": ("ADP1", "ADAPT"), "OP09": ("CN01", "Patient needs")}

def tabs(sid): return next((t for t in TABS if any(k == sid for k, _ in t)), [])

def active(sid):
    """Which side bar item a screen belongs under."""
    g, h = sid[:2], sid[2:]
    if sid == "CL02": return "CL02"
    if sid in ("CLM", "DNL", "RRL", "RRQ"): return "RV01"          # step 7's own pages nobody drew
    if sid in ("RDY", "OPN", "PRF"): return sid
    if sid in ("DOQ", "ACC", "LOP", "QBH", "SHP"): return "QA01"
    if sid == "LNS": return "BD04"
    if sid == "MEP": return "ME01"
    if sid == "MYW": return "AC04"
    if sid == "EXM": return "AS02"          # The outside exam sits with the scored runs
    if sid in ("ADD", "BAT", "EXP", "LEV", "RVW"): return "AD01"          # Adding, batches, expected answers, leaving, and are the flags real
    if sid == "DWN": return "OP05"
    if sid in ("PPL", "PSN", "PRT", "AC06"): return "AD01"          # People, protections and setup sit under Settings
    if g == "CL": return "CL01"
    if g in ("EV", "CM"): return {"EV": "EV01", "CM": "CM02"}[g]
    if g == "OP": return "OP05" if h in ("05", "06", "10") else "OP07" if h in ("07", "08") else "OP09" if h == "09" else "OP01"
    if g == "RF": return "RF01"
    if g == "CN": return "CN01"
    if g == "AD" and sid.startswith("ADP"): return "ADP1"
    if g == "BD": return "BD01" if h in ("01", "02", "03") else "BD04"
    return "AS02" if g == "AS" else g + "01"

def flask_path(p): return re.sub(r":(\w+)", r"<\1>", p)
def names(p): return re.findall(r"[:<](\w+)", p)

class Live:
    """The screens this running copy has. k.screen() fills it in."""
    def __init__(self): self.made = {}
    def add(self, sid, **kw): self.made[sid] = dict(ALL.get(sid, {}), id=sid, **kw)
    def get(self, sid): return self.made.get(sid)
    def may(self, sid, role):
        m = self.made.get(sid); from . import access
        return bool(m) and (role in m["only"] if m["only"] is not None else all(n in access.RULES.get(role, {}) for n in m["needs"]))
    def url(self, sid, **ctx):
        """The page's own address when everything it needs is known. Otherwise /go works out the right one."""
        if sid in ("IN01", "IN02"): ctx["case"] = ctx.get("patientId")          # a patient, whatever the page this came from calls a case
        p = self.made[sid]["path"]; need = names(p); ctx = {k: v for k, v in ctx.items() if v}
        if all(n in ctx for n in need):
            for n in need: p = re.sub(rf"<{n}>", str(ctx[n]), p)
            return p
        q = urlencode({k: v for k, v in ctx.items() if k in ("patientId", "referralId", "visitId", "episodeId", "claimId")})
        return f"/go/{sid}" + ("?" + q if q else "")
