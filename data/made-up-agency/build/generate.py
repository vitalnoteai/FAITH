"""Builds the whole made-up home health agency for FAITH. The same seed gives the same agency every time.
usage: python3 -I generate.py OUT_FOLDER        Python standard library only. Nothing in it is real."""
import sys, os, json, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chart import *
OUT = sys.argv[1]; R = RNG
for p in sorted(PL, key=lambda p: (p['ref'], p['n'])): build(p)
ALLV = [v for b in BR for v in W.rows[f"patients/{b.lower()}-visits.jsonl"]]; EMP = {r['staff_id']: r for r in STAFF}; ON = [p for p in PL if 'soc' in p]
some_day = lambda p: p['soc'] + TD(R.randrange(max(1, (p['end'] - p['soc']).days)))
# ---- open capacity by week, from the visits that were really booked, and what business development promised against it
book = collections.Counter((EMP[v['staff_id']]['branch'], v['discipline'], (D.fromisoformat(v['date']) - START).days // 7) for v in ALLV); wk = lambda d: (d - START).days // 7
CAPN = dict(SN=[('RN', 24), ('LPN', 28)], PT=[('PT', 25), ('PTA', 30)], OT=[('OT', 24), ('COTA', 28)], ST=[('ST', 24)], MSW=[('MSW', 18)], AIDE=[('AIDE', 28)])
OPEN = {(b, d, w): max(0, (sum(len(BYROLE[(r, b)]) * n for r, n in rs) - book[(b, d, w)]) // 3) for b in BR for d, rs in CAPN.items() for w in range(WEEKS_IN + 14)}
for p in ON:
    if 'promise_without_staff' in p['plants']: OPEN[(p['branch'], 'PT', wk(p['ref'] + TD(1)))] = 0
OPEN[('North', 'PT', wk(D(2026, 5, 5)))] = 1
for p in PL:
    pr = dict(promise_id=f"PRM-{p['id']}", referral_id=f"RFL-{p['id']}", patient_id=p['id'], rep=OFF[p['office']]['rep'], made=iso(p['ref']))
    if 'promise_without_staff' in p['plants']:
        W.add('operations/promises.jsonl', dict(pr, promised_start=iso(p['ref'] + TD(1)), disciplines=['PT'], openings_that_week=0)); v = KIND['promise_without_staff']
        KEY.append(dict(key_id=f"KEY-{len(KEY)+1:04d}", patient_id=p['id'], kind='promise_without_staff', what_is_wrong=v['say'], voices=v['voices'], who_can_settle_it=v['who'], closes_when=v['closes'], evidence=[pr['promise_id']], can_be_seen_from=iso(p['ref']), settled_on=None))
    elif 'soc' in p and (p['n'] == 0 or R.random() < .42):
        ds = [d for d in p['freq'] if d in ('SN', 'PT', 'ST')]; n = min(OPEN[(p['branch'], d, wk(p['soc']))] for d in ds)
        if n > 0: W.add('operations/promises.jsonl', dict(pr, promised_start=iso(p['soc']), disciplines=ds, openings_that_week=n))
for (b, d, w), n in sorted(OPEN.items()): W.add('operations/open-capacity.jsonl', dict(branch=b, discipline=d, week_of=iso(START + TD(7 * w)), booked_visits=book[(b, d, w)], openings_for_new_patients=n))
for w in range(-4, WEEKS_IN):
    for o in OFFICES:
        if R.random() < .45: W.add('operations/office-visits-by-business-development.jsonl', dict(date=iso(START + TD(7 * w + R.randrange(5))), rep=o['rep'], office_id=o['office_id'], who_was_seen=o['contact'], about=R.choice(["Asked for the hospital doctor's note with each packet", 'Left the one-page list of what home health needs', 'Asked how to reach the discharge desk on weekends', "Told them how last month's patients did", 'Returned a call about a late start']), follow_up=R.choice(['None', 'Call back Friday', 'Send the list again'])))
# ---- pay, time off, on call
PR = dict(RN=4100, LPN=2700, PT=5000, PTA=3100, OT=4800, COTA=3000, ST=4900, MSW=3700, AIDE=1650); work = collections.defaultdict(lambda: [0, 0.0, 0.0]); pay_m = collections.Counter()
for v in ALLV:
    if v['status'] == 'done': d = D.fromisoformat(v['date']); k = work[(v['staff_id'], iso(d - TD(d.weekday())))]; k[0] += 1; k[1] += v['miles']; k[2] += (dt.datetime.fromisoformat(v['end']) - dt.datetime.fromisoformat(v['start'])).seconds / 3600
for (s, w), (n, mi, hrs) in sorted(work.items()):
    paid = round(hrs + n * .45 + mi / 32, 1); cents = int(paid * PR[EMP[s]['role']]); miles = int(mi * 70); W.add('operations/payroll-weeks.jsonl', dict(staff_id=s, week_of=w, visits=n, visit_hours=round(hrs, 1), paid_hours=paid, miles=round(mi, 1), pay_cents=cents, mileage_cents=miles)); pay_m[w[:7]] += cents + miles
for r in STAFF:
    for _ in range(R.choice([0, 1, 1, 2])): d = START + TD(R.randrange(210)); W.add('operations/time-off.jsonl', dict(staff_id=r['staff_id'], from_=iso(d), to=iso(d + TD(R.choice([0, 0, 1, 4]))), kind=R.choice(['Sick', 'Vacation', 'Family'])))
for b in BR:
    r = BYROLE[('RN', b)]
    for i in range(230): d = START + TD(i); W.add('operations/on-call.jsonl', dict(date=iso(d), branch=b, from_='17:00', to='08:00', nurse=r[i % len(r)]['staff_id'], backup=r[(i + 3) % len(r)]['staff_id'], manager=BYROLE[('Branch manager', b)][0]['staff_id'], tested_at=at(d, 16, 45) if R.random() < .93 else None))
for p in ON:
    if R.random() < .17: W.add('operations/after-hours-calls.jsonl', dict(patient_id=p['id'], at=at(some_day(p), R.choice([18, 20, 21, 23]), R.randrange(60)), about=R.choice(['Fever', 'A fall with no injury', 'Pouch came off', 'Which pill to take tonight', 'Wants to move tomorrow']), answered_in_minutes=R.choice([2, 3, 5, 9, 14, 41]), outcome=R.choice(['A nurse talked it through', 'Visit made that night', 'Told to call 911, and the nurse stayed on the line', 'Passed to the day team'])))
# ---- quality and safety cases
line = [p for p in ON if set(TPL[p['tpl']]['needs']) & {'wound_care', 'catheter', 'injection_iv'}]
for k, n, pool, owner, opts in (('incidents', 46, ON, 'Quality lead', ['Fall during a visit', 'Fall found later', 'Medicine error, no harm', 'Dog bite to staff', 'Needle stick', 'Car accident on route']), ('infections', 38, line, 'Quality lead', ['Wound infection', 'Urinary infection', 'Redness at a line']), ('complaints', 29, ON, 'Compliance lead', ['Clinician came late', 'Different person every visit', 'Nobody called back', 'Rude on the phone', 'Missing supplies'])):
    for i in range(n): p = R.choice(pool); d = some_day(p); W.add(f'operations/{k}.jsonl', dict(case_id=f"{k[:3].upper()}-{i+1:03d}", patient_id=p['id'], branch=p['branch'], date=iso(d), what=R.choice(opts), owner=owner, opened=iso(d), closed=iso(d + TD(R.randint(3, 28))) if R.random() < .85 else None))
# ---- what other systems hold
payer_of = {p['id']: p['payer'] for p in PL}
for v in ALLV:
    if v['status'] != 'done': continue
    if payer_of[v['patient_id']] == 'PAY-6': W.add('operations/electronic-visit-verification.jsonl', dict(visit_id=v['visit_id'], patient_id=v['patient_id'], service=v['discipline'], staff_id=v['staff_id'], date=v['date'], place='Home', start=v['start'], end=v['end'], state_reply='Accepted' if R.random() > .03 else 'Rejected: time gap'))
    W.add('operations/chart-activity.jsonl', dict(at=v['synced_at'], staff_id=v['staff_id'], patient_id=v['patient_id'], did='Synced a visit', on=v['visit_id']))
for d, what in (('2026-03-14', 'Chart system slow for 3 hours'), ('2026-04-22', 'Chart system down 07:10 to 15:30'), ('2026-05-30', 'Fax company changed its sign-in'), ('2026-06-18', 'Clearinghouse replies a day late')): W.add('operations/vendor-notices.jsonl', dict(date=d, notice=what))
for i in range(160): W.add('operations/sign-ins.jsonl', dict(at=at(START + TD(R.randrange(200)), R.randint(5, 22), R.randrange(60)), staff_id=R.choice(STAFF)['staff_id'], device=R.choice(['Work phone', 'Tablet', 'Office computer']), result=R.choice(['Signed in'] * 9 + ['Wrong password'])))
for i in range(140): r = R.choice([x for x in STAFF if x['kind'] == 'Field']); W.add('operations/staff-messages.jsonl', dict(at=at(START + TD(R.randrange(200)), R.randint(7, 19), R.randrange(60)), from_=r['staff_id'], to=R.choice(BYROLE[('Patient care manager', r['branch'])] + BYROLE[('Scheduler', r['branch'])])['staff_id'], text=R.choice(['Running 30 minutes late to my 2 pm', 'Can someone take my last visit', 'Doctor called back, order coming', 'Out of size 7 gloves', 'Family asked for the same aide each time'])))
for o in OFFICES:
    if o['route'] == 'Referral platform':
        for i in range(12): W.add('operations/referral-platform.jsonl', dict(at=at(START + TD(R.randrange(140)), R.randint(8, 17), R.randrange(60)), office_id=o['office_id'], agencies_asked=R.randint(1, 5), we_answered_in_minutes=R.choice([6, 12, 25, 48, 130]), result=R.choice(['Sent to us', 'Sent to another agency', 'Withdrawn'])))
for p in PL: W.add('operations/phone-number-checks.jsonl', dict(patient_id=p['id'], checked=iso(p['ref']), kind=R.choice(['Mobile', 'Mobile', 'Landline', 'Internet phone']), changed_hands=R.random() < .01))
# ---- money that ties to the penny
dep = collections.Counter(); earned = collections.Counter(); cash = collections.Counter(); sup = collections.Counter()
for r in W.rows['operations/remittances.jsonl']: dep[(r['paid'], r['payer_id'])] += r['paid_cents']
for (d, py), n in sorted(dep.items()): W.add('operations/bank-deposits.jsonl', dict(date=d, payer_id=py, amount_cents=n)); cash[d[:7]] += n
for r in W.rows['operations/claims.jsonl']: earned[r['to'][:7]] += r['expected_cents']
for r in W.rows['operations/supplies.jsonl']: sup[r['ordered'][:7]] += r['cost_cents']
desk = sum(r['kind'] == 'Office' for r in STAFF) * 520000
for m in sorted(set(cash) | set(earned)):
    busy = earned[m] > 0
    for acct, n in (('Revenue earned', earned[m]), ('Cash received', cash[m]), ('Field pay and mileage', -pay_m[m]), ('Office pay', -desk * busy), ('Supplies', -sup[m]), ('Rent, software and insurance', -6400000 * busy)): W.add('operations/ledger.jsonl', dict(month=m, account=acct, amount_cents=n))
    W.add('operations/budget.jsonl', dict(month=m, revenue_cents=int(earned[m] * R.uniform(.95, 1.08)), field_pay_cents=int(pay_m[m] * R.uniform(.92, 1.03))))
sentm = [r for r in W.rows['operations/claims.jsonl'] if r['payer_id'] == 'PAY-1' and r['sent']]
for r in R.sample(sentm, 24): d = D.fromisoformat(r['sent']) + TD(5); W.add('operations/record-requests.jsonl', dict(claim_id=r['claim_id'], patient_id=r['patient_id'], asked=iso(d), due=iso(d + TD(45)), owner='Compliance lead', sent=iso(d + TD(R.randint(9, 38))), outcome=R.choice(['Paid', 'Paid', 'Paid', 'Part denied'])))
# ---- last year, the survey and Medicare's reports
for i in range(12):
    for b in BR: ad = int(BR[b]['n'] / 5 * R.uniform(.8, 1.05)); W.add('operations/last-year-by-month.jsonl', dict(month=f"2025-{i+1:02d}", branch=b, referrals=int(ad * 1.2), admissions=ad, average_census=int(ad * 1.8), visits=int(ad * 15.5), started_in_48_hours_percent=R.randint(86, 97) - 6 * (b == 'North'), hospital_stays_percent=round(R.uniform(12, 17), 1), revenue_cents=ad * 310000))
    if i < 9: W.add('operations/patient-survey-by-month.jsonl', dict(month=f"2026-{i+1:02d}", vendor='Clearwater Surveys (made up, stands in for an approved company)', sent=R.randint(80, 110), answered=R.randint(18, 34), would_recommend_percent=R.randint(74, 90), care_percent=R.randint(80, 93), communication_percent=R.randint(78, 91), comments=R.sample(['The nurse explained everything.', 'Never the same person twice.', 'They came when they said.', 'Hard to get a call back.', 'My therapist was wonderful.'], 2)))
for q in ('2025 Q2', '2025 Q3', '2025 Q4', '2026 Q1'):
    for m, lo, hi in (('Discharge function met', 52, 66), ('Discharged to the community', 68, 80), ('Hospital stay in the first 60 days', 13, 18), ('Better at taking pills', 60, 78), ('Less short of breath', 70, 88)): W.add('operations/medicare-reports.jsonl', dict(period=q, measure=m, agency_percent=round(R.uniform(lo, hi), 1), state_percent=round((lo + hi) / 2, 1), nation_percent=round((lo + hi) / 2 + 1.2, 1), label="Made up, in the shape of the agency's own Medicare reports"))
for q, topic in (('2026-02-19', 'Falls'), ('2026-05-21', 'Late first visits in the north branch'), ('2026-08-20', 'Unsigned orders')): W.add('operations/quality-and-board-meetings.jsonl', dict(date=q, meeting='Governing body and quality program', looked_at=topic, decided=f"One change for {topic.lower()}, checked again next quarter", owner='Quality lead'))
# ---- tables that rarely change
strip = lambda rows, *gone: [{k: v for k, v in r.items() if k not in gone} for r in rows]; T = {}
T['agency/branches.csv'] = [dict(branch=b, towns='; '.join(TOWNS[b]), manager=BYROLE[('Branch manager', b)][0]['staff_id'], made_up=True) for b in BR]
T['agency/staff.csv'] = STAFF; T['agency/credentials.csv'] = CREDS; T['agency/training.csv'] = TRAIN; T['agency/payers.csv'] = [dict(p, made_up=True) for p in PAYERS]; T['agency/practitioners.csv'] = DOCS
T['agency/payer-visit-rates.csv'] = [dict(discipline=d, payer_id=y, rate_cents=c, made_up=True) for d, v in RATE.items() for y, c in v.items()]
T['agency/referral-offices.csv'] = strip(OFFICES, 'packets', 'patients', 'weight'); T['answer-key/office-truth.csv'] = [dict(office_id=o['office_id'], packets=o['packets'], patients=o['patients']) for o in OFFICES]; T['answer-key/branch-truth.csv'] = [dict(branch=b, true_story=v['note']) for b, v in BR.items()]
T['agency/policies.csv'] = [dict(policy=a, says=b, owner=c, made_up=True) for a, b, c in (('Accepting patients', 'The same questions for every referral: needs, caseload, staffing and staff skills. The reason for any no is written', 'Administrator'), ('Major change in condition', 'A fall with injury, a new pressure injury, a drop or gain of two levels in three daily tasks, or a new high-risk medicine', 'Director of nursing'), ('Orders', 'Sent the next day. A reminder on day 7 and day 14. Late after 30 days', 'Director of nursing'), ('Missed visits', 'Written the same day with the reason, and the doctor is told', 'Branch manager'), ('No answer at the door', 'Call, call the helper, then call the manager before leaving', 'Branch manager'), ('After discharge', 'A nurse calls within 2 business days', 'Quality lead'), ('Wound photos', 'Weekly, on the work device only', 'Director of nursing'), ('Texting patients', 'Only with a yes on file. Stop means stop', 'Privacy officer'), ('Emergency plan', 'Patients are sorted into three groups by risk each Friday', 'Administrator'))]
T['agency/vendor-contracts.csv'] = [dict(vendor=a, supplies=b, ends=c, made_up=True) for a, b, c in (('Homestead Chart (made up)', 'Chart system', '2027-12-31'), ('Relay Clearing (made up)', 'Claims', '2027-03-31'), ('Paperbird Fax (made up)', 'Fax', '2026-12-31'), ('Clearwater Surveys (made up)', 'Patient survey', '2027-06-30'), ('Marlow Home Supply (made up)', 'Supplies', '2026-10-31'), ('Tallgrass Payroll (made up)', 'Payroll', '2027-01-31'))]
def dump(path, rows):
    f = os.path.join(OUT, path); os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'w', encoding='utf-8', newline='') as h:
        if path.endswith('.csv'): w = csv.DictWriter(h, list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
        else:
            for r in rows: h.write(json.dumps({'from' if k == 'from_' else k: v for k, v in r.items()}, ensure_ascii=False) + '\n')
for n, r in list(W.rows.items()) + list(T.items()): dump(n, r)
for n, r in (('planted-mistakes', KEY), ('looks-wrong-but-is-fine', LOOK), ('patient-truth', TRUTH), ('noise', NOISE), ('adapt-expected', ADAPT)): dump(f'answer-key/{n}.jsonl', r)
print('mistakes', len(KEY), '| patients with one', len({k['patient_id'] for k in KEY}), '| clean patients that look wrong', len({k['patient_id'] for k in LOOK}), '| visits', len(ALLV), '| documents', sum(len(W.rows[f"patients/{b.lower()}-documents.jsonl"]) for b in BR))
