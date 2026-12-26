# The organization, the people, the payers, the offices and which patient gets which mistake.
import random, datetime as dt, collections
from bank import *
RNG = random.Random(20261225); D = dt.date; TD = dt.timedelta
START, WEEKS_IN = D(2026, 2, 2), 21
def iso(d): return d.isoformat()
def at(d, h, m=0): return f"{d.isoformat()}T{h:02d}:{m:02d}"
def add_bus(d, n):
    while n:
        d += TD(1); n -= d.weekday() < 5
    return d
BR = {'North': dict(n=235, note='The struggling branch: short of therapists and slow to hear about hospital discharges'),
      'South': dict(n=280, note='The steady branch'), 'East': dict(n=250, note='A new manager since January'),
      'West': dict(n=235, note='Long drives and weak phone signal')}
ROSTER = {'RN': dict(North=5, South=7, East=6, West=6), 'LPN': dict(North=2, South=2, East=2, West=2),      # sized to about 22 visits a week each
          'PT': dict(North=1, South=2, East=2, West=2), 'PTA': dict(North=2, South=3, East=3, West=2),
          'OT': dict(North=1, South=1, East=1, West=1), 'COTA': dict(North=1, South=1, East=1, West=1),
          'ST': dict(North=1, South=1, East=1, West=1), 'MSW': dict(North=1, South=1, East=1, West=1),
          'AIDE': dict(North=3, South=3, East=4, West=4)}
SEATS = [(s, None) for s in ('Administrator', 'Director of nursing', 'Compliance lead', 'Quality lead', 'Billing lead', 'Finance lead', 'Privacy officer', 'Human resources lead', 'Information systems lead', 'Supply clerk')]
SEATS += [(s, b) for b in BR for s in ('Branch manager', 'Patient care manager', 'Patient care manager', 'Intake nurse', 'Intake coordinator', 'Scheduler', 'Orders clerk', 'Authorization clerk')]
SEATS += [('Biller', None)] * 4 + [('Coder', None)] * 3 + [('Business development', b) for b in ('North', 'North', 'South', 'South', 'East', 'West')]
used_names = {('Dana', 'Greyling'), ('Ruth', 'Ellingsworth')}
def person():
    while True:
        s = RNG.choice('FFM'); n = (RNG.choice(FIRST_F if s == 'F' else FIRST_M), RNG.choice(LAST))
        if n not in used_names: used_names.add(n); return n[0], n[1], s
STAFF = []; BYROLE = collections.defaultdict(list)
def hire(role, branch, kind, name=None):
    f, l, _ = name or person()
    r = dict(staff_id=f"EMP-{len(STAFF)+1:03d}", first=f, last=l, role=role, kind=kind, branch=branch or 'All',
             hired=iso(D(2026, 1, 1) - TD(RNG.randint(40, 4200))), employment='Full time' if kind == 'Office' or name or RNG.random() < .83 else 'Part time',
             languages='English' + (', Spanish' if RNG.random() < .12 else ''), territory=RNG.choice(TOWNS[branch]) if branch else 'All', skills='',
             phone=f"555-01{len(STAFF) % 100:02d}", made_up=True)
    if role == 'RN': r['skills'] = '; '.join(sorted(RNG.sample(['wound care', 'central lines', 'ostomy', 'airway tubes', 'feeding tubes', 'heart failure', 'diabetes teaching'], 3)))
    STAFF.append(r); BYROLE[(role, branch)].append(r); return r
DANA = hire('RN', 'North', 'Field', ('Dana', 'Greyling', 'F'))
for role, per in ROSTER.items():
    for b, n in per.items():
        for _ in range(n - (role == 'RN' and b == 'North')): hire(role, b, 'Field')
for s, b in SEATS: hire(s, b, 'Office')
for b in BR:
    for r in BYROLE[('RN', b)][1:4]: r['skills'] = 'psychiatric nursing; ' + r['skills']
LICENSE = {'RN': 'Registered nurse license', 'LPN': 'Practical nurse license', 'PT': 'Physical therapist license', 'PTA': 'Physical therapist assistant license',
           'OT': 'Occupational therapist license', 'COTA': 'Occupational therapy assistant license', 'ST': 'Speech therapist license', 'MSW': 'Social worker license', 'AIDE': 'Home health aide registry'}
CREDS, TRAIN = [], []
for r in STAFF:
    if r['kind'] == 'Field':
        for what in (LICENSE[r['role']], 'CPR card', 'Driver license', 'Car insurance', 'Background check', 'Exclusion list check'):
            CREDS.append(dict(staff_id=r['staff_id'], credential=what, number=f"MADEUP-{RNG.randint(10000, 99999)}", state='Marlow (made up)', expires=iso(D(2026, 3, 1) + TD(RNG.randint(0, 700))), last_checked=iso(D(2026, 1, 5) + TD(RNG.randint(0, 120))), result='Clear', made_up=True))
    for what in ['Privacy yearly', 'Infection control yearly', 'Emergency plan drill'] + (['OASIS scoring'] if r['role'] in ('RN', 'PT', 'OT', 'ST') else []) + (['Aide 12 hours yearly'] if r['role'] == 'AIDE' else []):
        TRAIN.append(dict(staff_id=r['staff_id'], course=what, completed=iso(D(2025, 7, 1) + TD(RNG.randint(0, 330))), score=RNG.choice([80, 85, 90, 95, 100]), made_up=True))
def payer(i, name, kind, approval, block='', again='', days='', appeal=60, net='In network'):
    return dict(payer_id=f'PAY-{i}', name=name, kind=kind, approval=approval, first_block=block, ask_again_when_left=again, decision_days=days, appeal_days=appeal, network=net)
PAYERS = [payer(1, 'Traditional Medicare', 'Medicare', 'None needed', appeal=120, net='Any'),
          payer(2, 'Heron Advantage (made up)', 'Medicare Advantage', 'Before the second visit', 10, 4, 3),
          payer(3, 'Copperfield Senior Plan (made up)', 'Medicare Advantage', 'Before the first visit', 6, 3, 5),
          payer(4, 'Blue Finch Complete (made up)', 'Medicare Advantage', 'Within 2 days after start', 14, 5, 2, 65),
          payer(5, 'Tanglewood Gold (made up)', 'Medicare Advantage', 'Before the first visit', 8, 4, 7),
          payer(6, 'Marlow Medicaid (made up)', 'Medicaid', 'None needed for the first 60 days', appeal=30, net='Any')]
PAY = {p['payer_id']: p for p in PAYERS}
RATE = {d: {f'PAY-{i}': int(RNG.uniform(.88, 1.12) * base) * 100 for i in range(2, 7)} for d, base in dict(SN=128, PT=140, OT=138, ST=150, MSW=170, AIDE=52).items()}
OFFICES = []; bds = [r for r in STAFF if r['role'] == 'Business development']
for i, k in enumerate(['Hospital'] * 6 + ['Surgeon office'] * 4 + ['Clinic'] * 9 + ['Rehab center'] * 4 + ['Wound center', 'Cancer center'], 1):
    b = list(BR)[(i - 1) % 4]; f, l, _ = person(); mine = [x for x in bds if x['branch'] == b]
    OFFICES.append(dict(office_id=f"REF-{i:02d}", name=f"{LAST[(i * 7) % len(LAST)]} {k} (made up)", kind=k, branch=b, contact=f"{f} {l}", route=RNG.choice(['Fax', 'Fax', 'Referral platform', 'Secure email']),
        packets='Poor' if i in (3, 8, 13, 21) else 'Good', patients='Sicker than most' if i in (2, 11, 24) else 'Usual mix', weight=.35 if i in (18, 19, 22, 23) else 2.4 if k == 'Hospital' else 1, rep=mine[i % len(mine)]['staff_id'], made_up=True))
OFF = {o['office_id']: o for o in OFFICES}
DOCS = []; BYOFF = collections.defaultdict(list)
for i in range(1, 61):
    f, l, _ = person()
    DOCS.append(dict(practitioner_id=f"DOC-{i:03d}", name=f"{f} {l}", title=RNG.choice(['MD', 'MD', 'DO', 'NP', 'PA']), office_id=OFFICES[(i - 1) % 25]['office_id'], npi='MADEUP', signs_through=RNG.choice(['Fax', 'Portal', 'Chart']), usual_days_to_sign=RNG.choice([3, 5, 6, 8, 10, 14]), made_up=True)); BYOFF[DOCS[-1]['office_id']].append(DOCS[-1])
FOLLOWERS = [x for x in DOCS if OFF[x['office_id']]['kind'] != 'Hospital']
# ---- the patients
Q = dict(hip_repair=60, knee=70, heart_failure=80, copd_oxygen=44, stroke=52, foot_ulcer=44, pressure_ulcer=40, surgical_infection=44, ostomy=34, catheter=34, iv_antibiotic=30, b12=30, tube_feeding=32, airway=30, risky_pills=40,
         parkinson_maint=44, spinal_program=32, depression=32, phlebitis_heat=32, complex_plan=34, pneumonia=50, new_insulin=40, frail_decline=40, fits_nothing=32)
assert sum(Q.values()) == 1000
for k in ('risky_pills', 'b12', 'tube_feeding'): TPL[k]['traj'] = 'improve'
CHAIR = ('spinal_program', 'pressure_ulcer', 'airway')      # these patients use a wheelchair
order = [k for k, n in Q.items() for _ in range(n)]; RNG.shuffle(order); i = order.index('hip_repair'); order[0], order[i] = order[i], order[0]
branches = [b for b, v in BR.items() for _ in range(v['n'])]; RNG.shuffle(branches); i = branches.index('North'); branches[0], branches[i] = branches[i], branches[0]
PL = []
for n in range(1000):
    k, b = order[n], branches[n]; f, l, s = person() if n else ('Ruth', 'Ellingsworth', 'F')
    age = 78 if not n else RNG.randint(38, 60) if k in ('spinal_program', 'airway') else RNG.randint(66, 96)
    ref = START + TD(RNG.randrange(WEEKS_IN * 7))
    if ref.weekday() > 4 and RNG.random() < .7: ref = max(START, ref - TD(2))
    r = RNG.random(); pay = 'PAY-1' if not n or r < .58 else 'PAY-6' if r > .92 or age < 65 else f'PAY-{RNG.randint(2, 5)}'
    offs = [o for o in OFFICES if o['branch'] == b]
    if TPL[k]['hosp']: offs = [o for o in offs if o['kind'] in ('Hospital', 'Rehab center', 'Surgeon office')] or offs
    PL.append(dict(n=n, id=f"MU-{n+1:04d}", tpl=k, branch=b, first=f, last=l, sex=s, age=age, ref=ref if n else D(2026, 5, 4), payer=pay, office=RNG.choices(offs, [o['weight'] for o in offs])[0]['office_id'], event='plain' if n else 'story', plants=set(), weeks_more=0))
for a, c in ((40, 41), (200, 640)):      # two pairs of patients share a name
    for x in ('first', 'last', 'sex'): PL[c][x] = PL[a][x]
fr = lambda p: TPL[p['tpl']]['freq']
wks = lambda p: max(sum(w for _, w in v) for v in fr(p).values())
rest = PL[1:]; RNG.shuffle(rest); big = [k for k, v in Q.items() if v >= 44]
def give(ev, cnt, ok):
    got = [p for p in rest if p['event'] == 'plain' and ok(p)][:cnt]; assert len(got) == cnt, (ev, len(got))
    for p in got: p['event'] = ev
long_ = lambda p: wks(p) >= 6
give('declined', 34, lambda p: p['tpl'] in big); give('not_admitted', 34, lambda p: p['tpl'] in big)
give('death', 34, lambda p: long_(p) and p['age'] > 70); give('transfer_dc', 36, long_)
give('resume', 72, lambda p: long_(p) and p['tpl'] != 'fits_nothing'); give('late_return', 35, lambda p: long_(p) and p['tpl'] not in ('fits_nothing', 'catheter'))
give('observation', 36, long_); give('major_change', 40, long_)
for i, p in enumerate([p for p in PL if p['event'] == 'late_return']): p['ret'] = 55 + i % 7
for p in PL:
    if p['event'] == 'late_return': p['weeks_more'] = RNG.randint(4, 7)
    elif p['event'] in ('plain', 'resume', 'observation', 'major_change') and long_(p) and p['tpl'] not in ('fits_nothing', 'knee') and RNG.random() < .30: p['weeks_more'] = RNG.randint(3, 8)
# ---- the planted mistakes, chosen before anything is written
MA = lambda p: PAY[p['payer']]['kind'] == 'Medicare Advantage'
tot = lambda p: wks(p) + p['weeks_more']; plain = lambda p: p['event'] == 'plain'
ends = lambda p: p['event'] in ('plain', 'resume', 'observation', 'major_change', 'late_return'); full = lambda p: p['event'] in ('plain', 'observation', 'major_change')
def kind(ok, voices, who, closes, say): return dict(ok=ok, voices=voices, who=who, closes=closes, say=say)
KIND = collections.OrderedDict(
 order_vs_note=kind(lambda p: p['tpl'] in ('hip_repair', 'surgical_infection') and plain(p) and not p['weeks_more'], 'Documentation against order', 'The ordering office', 'A new signed order, or a signed note saying nursing is not wanted', 'The order asks for physical therapy only. The hospital note describes a draining incision.'),
 visit_note_wrong_problem=kind(lambda p: p['event'] != 'late_return', 'Documentation against twins', 'The office that sent the referral', 'A visit note about the reason for home health, dated 90 days before to 30 days after the start', 'The face-to-face visit note is about something else.'),
 visit_note_out_of_window=kind(lambda p: True, 'Documentation against twins', 'The office that sent the referral', 'A visit note dated 90 days before to 30 days after the start', 'The face-to-face visit is dated outside the window.'),
 late_resumption=kind(lambda p: p['event'] == 'resume', 'Record against rule', 'The patient care manager', 'A note saying why it was late, with the visit done', 'The resumption visit came more than 2 days after the patient got home, with no ordered date.'),
 need_ended_visits_went_on=kind(lambda p: p['tpl'] in ('foot_ulcer', 'surgical_infection', 'hip_repair', 'new_insulin') and plain(p), 'Clinician against twins', 'The nurse', 'A note naming the skilled need, or nursing ends', 'The reason for nursing ended and nursing visits continued.'),
 scores_contradict=kind(lambda p: 'AIDE' in fr(p) and full(p), 'Clinician against documentation', 'The clinician who scored it', 'A corrected score, or a note on why both are right', 'The score says no help with the toilet. The aide helped by hand on every visit that week.'),
 order_never_signed=kind(ends, 'Order against rule', 'The orders clerk, then the office', 'The signed order', 'An order has no signature more than 30 days after it was sent.'),
 unsigned_note_on_claim=kind(ends, 'Documentation against rule', 'The clinician who made the visit', 'The signed note, or the visit comes off the claim', 'A visit is on the claim and its note was never signed.'),
 therapy_check_late=kind(lambda p: plain(p) and 'PT' in fr(p) and sum(w for _, w in fr(p)['PT']) + (sum(w for _, w in fr(p)['PT']) >= wks(p) - 1) * p['weeks_more'] >= 7, 'Record against rule', 'The therapist', 'The reassessment, and a decision on the visits made after day 30', 'More than 30 days passed without the therapist measuring function again.'),
 aide_supervision_late=kind(lambda p: 'AIDE' in fr(p) and plain(p), 'Record against rule', 'The nurse', 'The supervision visit and a note', 'More than 14 days passed without aide supervision.'),
 medicine_lists_disagree=kind(lambda p: TPL[p['tpl']]['hosp'] and p['tpl'] not in ('hip_repair', 'risky_pills', 'knee'), 'Documentation against documentation', 'The nurse with the prescriber', 'One settled list, with who settled it', 'The hospital list has a blood thinner and the office list does not. Nobody settled it.'),
 ordered_visit_not_made=kind(ends, 'Order against record', 'The scheduler', 'A missed-visit note and word to the doctor', 'An ordered visit never happened and nothing says why.'),
 notice_late=kind(lambda p: p['payer'] == 'PAY-1', 'Record against rule', 'Billing', 'The notice is filed and the late days are priced', 'The notice of admission went to Medicare more than 5 days after the start.'),
 recertification_outside_window=kind(lambda p: tot(p) >= 11 and full(p), 'Record against rule', 'The assigned clinician', 'A note saying why, and a question to the Medicare contractor', 'The recertification assessment was outside days 56 to 60.'),
 homebound_contradicted=kind(lambda p: p['tpl'] not in ('airway', 'spinal_program', 'frail_decline', 'stroke'), 'Clinician against documentation', 'The clinician', 'A note on what is true about leaving home', 'One note says leaving home is hard. Another says the patient drives to a job.'),
 visits_past_approval=kind(lambda p: MA(p) and ends(p), 'Record against payer', 'The authorization clerk', 'An approval that covers the visits, or the visits come off the claim', 'More visits were made than the plan approved.'),
 wrong_person_did_assessment=kind(lambda p: tot(p) >= 11 and full(p) and 'SN' in fr(p), 'Record against rule', 'The patient care manager', 'The assessment done by someone who may do it', 'A practical nurse completed the recertification assessment.'),
 note_copied_forward=kind(lambda p: 'SN' in fr(p) and plain(p) and sum(c * w for c, w in fr(p)['SN']) >= 8, 'Clinician against documentation', 'The nurse', 'A corrected entry, or a note that the numbers are right', 'Three nursing visits in a row have exactly the same vital signs.'),
 transfer_recorded_late=kind(lambda p: p['event'] in ('resume', 'transfer_dc', 'late_return'), 'Record against rule', 'The patient care manager', 'The transfer record, with why it was late', 'The transfer record came more than 2 days after the agency knew.'),
 diagnosis_not_in_doctors_record=kind(lambda p: True, 'Order against documentation', 'The coder, then the office', "The words in the doctor's record, or the code comes off", "A diagnosis on the plan is in no provider's note."),
 goal_said_met_and_not_met=kind(lambda p: 'PT' in fr(p) and 'SN' in fr(p) and plain(p) and p['tpl'] != 'hip_repair', 'Clinician against clinician', 'The patient care manager', 'A corrected entry by whoever has it wrong', 'The discharge says the walking goal was met. The therapist wrote that it was not.'),
 promise_without_staff=kind(lambda p: 'PT' in fr(p) and p['event'] in ('plain', 'resume', 'observation') and not (p['branch'] == 'North' and D(2026, 5, 1) <= p['ref'] <= D(2026, 5, 11)), 'Promise against capacity', 'Business development and the clinical lead', 'Both leads agree on what changes', 'A start was promised for a week with no therapist open.'),
 discharge_summary_late=kind(full, 'Record against rule', 'The last clinician', 'The summary sent, with why it was late', 'The discharge summary went out more than 5 business days after discharge.'),
 first_visit_late=kind(lambda p: True, 'Record against rule', 'Intake', 'A note saying why, or an ordered start date', 'The first visit was more than 48 hours after the referral, with no ordered date.'))
CONFLICT = [set(x.split()) for x in ('visit_note_wrong_problem visit_note_out_of_window', 'order_vs_note need_ended_visits_went_on', 'order_vs_note goal_said_met_and_not_met', 'order_vs_note note_copied_forward', 'order_vs_note scores_contradict', 'order_vs_note aide_supervision_late',
    'order_vs_note promise_without_staff', 'order_vs_note therapy_check_late', 'recertification_outside_window wrong_person_did_assessment', 'need_ended_visits_went_on note_copied_forward', 'aide_supervision_late scores_contradict')]
live = [p for p in PL if p['event'] not in ('declined', 'not_admitted', 'story')]; cnt = collections.Counter(); PER = 33; MAXP = 399
poor = {o['office_id'] for o in OFFICES if o['packets'] == 'Poor'}
def fit(p, k): return KIND[k]['ok'](p) and k not in p['plants'] and not any(k in c and p['plants'] & c for c in CONFLICT)
supply = {k: [p for p in live if v['ok'](p)] for k, v in KIND.items()}
for k in sorted(KIND, key=lambda k: len(supply[k])):
    pool = supply[k][:]; RNG.shuffle(pool)
    if k.startswith('visit_note') or k == 'medicine_lists_disagree': pool.sort(key=lambda p: p['office'] not in poor)
    if k in ('late_resumption', 'transfer_recorded_late', 'promise_without_staff'): pool.sort(key=lambda p: p['branch'] != 'North')
    for have in (0, 1, 2):
        for p in pool:
            if cnt[k] >= (18 if have == 0 else PER): break
            if len(p['plants']) != have or not fit(p, k) or (have == 0 and sum(bool(x['plants']) for x in live) >= MAXP): continue
            p['plants'].add(k); cnt[k] += 1
    if cnt[k] < 30:
        for p in pool:
            if cnt[k] >= 30: break
            if len(p['plants']) < 3 and fit(p, k) and (p['plants'] or sum(bool(x['plants']) for x in live) < MAXP): p['plants'].add(k); cnt[k] += 1
    assert cnt[k] >= 30, (k, cnt[k], len(supply[k]))
short = MAXP - sum(bool(p['plants']) for p in live)
for p in sorted(live, key=lambda p: RNG.random()):
    if short > 0 and not p['plants']:
        for k in sorted(KIND, key=lambda k: cnt[k]):
            if KIND[k]['ok'](p): p['plants'].add(k); cnt[k] += 1; short -= 1; break
class Files:
    def __init__(s): s.rows = collections.OrderedDict()
    def add(s, name, r): r['made_up'] = True; s.rows.setdefault(name, []).append(r); return r
W = Files(); KEY = []; LOOK = []; TRUTH = []; NOISE = []; ADAPT = []
