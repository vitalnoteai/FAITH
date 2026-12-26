# One patient at a time: the referral packet, the schedule, every visit, assessment, order, approval, claim and what came after.
import re
from agency import *
LOAD = collections.Counter(); FREE_AT = {}; LIMIT = dict(RN=6, LPN=7, PT=7, PTA=8, OT=6, COTA=7, ST=6, MSW=5, AIDE=8)
DISC = dict(RN='SN', LPN='SN', PT='PT', PTA='PT', OT='OT', COTA='OT', ST='ST', MSW='MSW', AIDE='AIDE')
FULLD = dict(SN='Skilled nursing', PT='Physical therapy', OT='Occupational therapy', ST='Speech therapy', MSW='Medical social work', AIDE='Home health aide')
OFFS = dict(SN={1: [2], 2: [0, 3], 3: [0, 2, 4]}, PT={1: [3], 2: [1, 4], 3: [1, 3, 5]}, OT={1: [4], 2: [2, 4]}, ST={1: [1], 2: [2, 4]}, MSW={1: [3]}, AIDE={1: [2], 2: [1, 4], 3: [0, 2, 4]})
GG = ['eating', 'oral_hygiene', 'toileting_hygiene', 'roll_left_right', 'lying_to_sitting', 'sit_to_stand', 'chair_transfer', 'toilet_transfer', 'walk_10_feet', 'walk_50_feet']
ORDER = ['vital_signs', 'assessment', 'skin', 'diagnoses', 'medicines', 'interventions', 'plan_of_care', 'orders', 'aide_plan', 'coordination', 'narrative', 'signatures']
SEC_NEED = dict(SN=['vital_signs', 'assessment', 'interventions', 'narrative', 'signatures'], TH=['vital_signs', 'assessment', 'interventions', 'narrative', 'signatures'], AIDE=['interventions', 'signatures'],
    MSW=['assessment', 'interventions', 'coordination', 'narrative', 'signatures'], FULL=['vital_signs', 'assessment', 'skin', 'diagnoses', 'medicines', 'interventions', 'plan_of_care', 'orders', 'narrative', 'signatures'], SHORT=['narrative'])
ASK = dict(vital_signs='What were the vital signs today?', assessment='What did you find when you assessed today?', skin='What does the skin look like today?', medicines='Did the bottles in the home match the list?', interventions='What did you do today, and how did the patient respond?',
    narrative='How does today compare with last time, and what comes next?', plan_of_care='What are the goals, and what matters most to the patient?', orders='Which orders were confirmed, and with whom?', coordination='Who was told, and what did they say?')
DID = dict(wound_care='Cleaned, packed and dressed the wound as ordered. Pain 3 of 10 during, 1 after.', injection_iv='Gave the medicine as ordered and stayed to watch for a reaction. None seen.', catheter='Changed the catheter as ordered. Tolerated with mild pressure only.', ostomy='Changed the pouch and checked the fit.',
    tube_airway='Gave the ordered care and checked for trouble after. None seen.', oxygen='Checked oxygen at rest and after walking to the kitchen.', psychiatric_nursing='Worked on the coping plan for bad mornings and set one small goal.', heat_treatment='Applied the ordered moist heat and checked the skin through it.',
    rehab_nursing='Ran the bowel program with the caregiver watching.', managing_plan='Went over the log with the family and changed two instructions.', oral_medicines='Checked for side effects of the medicine changes and called the results in.', observation='Compared today with the last three visits and with the call limits.')
FULLV = ('SOC', 'ROC', 'RECERT', 'FOLLOWUP', 'DC'); CHECKS = ('EVAL', 'REASSESS', 'SOC', 'ROC', 'RECERT', 'FOLLOWUP', 'DC', 'DISC_DC')
QUAL = dict(SN='RN', PT='PT', OT='OT', ST='ST')
def tool(d): return 'OASIS-E1' if d < D(2026, 4, 1) else 'OASIS-E2'
def staff_for(role, branch, d, prefer=None, skill=None):
    free = lambda pool: [r for r in pool if LOAD[(r['staff_id'], d)] < LIMIT[role]]
    pool = [r for r in BYROLE[(role, branch)] if not skill or skill in r['skills']]
    if prefer and free([prefer]): r = prefer
    else:
        ok = free(pool) or free(BYROLE[(role, branch)]) or free([r for b in BR for r in BYROLE[(role, b)]]) or pool
        r = min(ok, key=lambda r: (LOAD[(r['staff_id'], d)], RNG.random()))
    LOAD[(r['staff_id'], d)] += 1; return r
def slots(d, seq, d0):
    out, w = [], 0
    for n, weeks in seq:
        for _ in range(weeks):
            for o in OFFS[d].get(n, []):
                x = d0 + TD(7 * w + o); x += TD({5: -1, 6: 1}.get(x.weekday(), 0))
                if x >= d0 and x not in out: out.append(x)
            w += 1
    return sorted(out)
def said(f): return '; '.join(f"{FULLD[d]} " + ', then '.join(f"{n} a week for {w} week{'s' if w > 1 else ''}" for n, w in v if n) for d, v in f.items())

SHORT = [('Blood pressure', 'BP'), ('patient', 'pt'), ('Patient', 'pt'), (' with ', ' w/ '), ('without', 'w/o'), ('medicines', 'meds'), ('Walked', 'amb'), (' feet', ' ft'), ('Assessment', 'assess'), ('temperature', 'temp'), ('as ordered', 'per order'), ('Tolerated', 'tol'), ('minutes', 'min'), ('caregiver', 'cg'), ('discharge', 'dc'), ('doctor', 'MD')]
OPEN_ = ['okay so ', 'um ', 'let me see ', 'alright ', '']; JOIN = [' and um ', ' okay ', ' also ', ' uh ', ' and then ']
def speak(lines, voice, fixed, n):
    # voice 0 is plain, 1 is shorthand, 2 thinks out loud. Now and then someone says a wrong number and fixes it.
    s = [x.rstrip('.') for x in lines]
    if RNG.random() < .04:
        for i, x in enumerate(s):
            m = re.search(r'(?<![\d.-])(\d{2,3})(?= (?:feet|pounds|of \d|mL|seconds))', x)
            if m: s[i] = x[:m.start()] + str(int(m[1]) + RNG.choice([-7, 9, 11])) + ' no wait ' + x[m.start():]; fixed.append(str(n)); break
    if voice == 1:
        for a, b in SHORT: s = [x.replace(a, b) for x in s]
        return '. '.join(s)
    if voice == 2:
        low = [x[0].lower() + x[1:] for x in s]; out = RNG.choice(OPEN_) + low[0]
        for x in low[1:]: out += RNG.choice(JOIN) + x
        return out
    return '. '.join(s) + '.'

def build(p):
    R = RNG; t = TPL[p['tpl']]; pid = p['id']; pl = p['plants']; ev = p['event']; ruth = ev == 'story'; low = p['branch'].lower(); who = f"{p['first']} {p['last']}"
    she, her, self_ = ('She', 'her', 'herself') if p['sex'] == 'F' else ('He', 'his', 'himself'); count = collections.Counter()
    clean = not pl and not ruth
    def new(k): count[k] += 1; return f"{pid}-{k}{count[k]:02d}"
    def doc(kind_, d, text, author, signed='same', known=None, **kw):
        return W.add(f'patients/{low}-documents.jsonl', dict(doc_id=new('D'), patient_id=pid, kind=kind_, dated=iso(d), known_at=known or at(d, R.randint(8, 17), R.randrange(60)), author=author, signed_at=iso(d) if signed == 'same' else signed, text=text, **kw))
    def key(k, evidence, seen, settled=None, say=None):
        v = KIND[k]; KEY.append(dict(key_id=f"KEY-{len(KEY)+1:04d}", patient_id=pid, kind=k, what_is_wrong=say or v['say'], voices=v['voices'], who_can_settle_it=v['who'], closes_when=v['closes'], evidence=evidence, can_be_seen_from=iso(seen), settled_on=settled))
    def look(k, why, evidence): LOOK.append(dict(patient_id=pid, looks_like=k, why_it_is_fine=why, evidence=evidence))
    off = OFF[p['office']]; dr = R.choice(BYOFF[p['office']]); follow = dr if off['kind'] != 'Hospital' else R.choice(FOLLOWERS); fits = p['tpl'] != 'fits_nothing'; odd = R.choice(ODD)
    setting = t['setting'] if fits else f"weakness, and a request for {odd[0]}"; purpose = t['purpose'] or odd[0]; label = t['label'] if fits else odd[1]
    lang = R.choice(LANG); pay = PAY[p['payer']]; member = f"MADEUP{p['n']+1:05d}"
    pat = W.add(f'patients/{low}-patients.jsonl', dict(patient_id=pid, first=p['first'], last=p['last'], sex=p['sex'], birth_date=iso(D(2025 - p['age'], 1 + p['n'] % 12, 1 + p['n'] % 27)) if not ruth else '1948-01-01', age=p['age'], branch=p['branch'],
        address=f"{R.randint(100, 9900)} {R.choice(STREETS)}, {R.choice(TOWNS[p['branch']])}, Marlow (made up)", phone=f"555-01{R.randint(0, 99):02d}", phone_kind=R.choice(['Mobile'] * 3 + ['Landline', "Family member's mobile"]), texting=R.choice(['Yes', 'Yes', 'No', 'Asked to stop']),
        language=lang, needs_interpreter=lang != 'English', lives=R.choice(['alone', 'with a spouse', 'with a daughter', 'with a son']) if not ruth else 'with her husband', helper=R.choice(['Spouse', 'Daughter', 'Son', 'Neighbor', 'None']) if not ruth else 'Husband',
        payer_id=p['payer'], member_number=member, second_payer='PAY-6' if p['payer'] == 'PAY-1' and R.random() < .12 and not ruth else '', home_hazards=R.choice(['Two steps to the porch, no rail', 'Loose rugs in the hall', 'Dogs in the yard', 'Poor phone signal', 'None seen', 'None seen']) if not ruth else 'Porch step',
        advance_directive=R.choice(['On file', 'Offered and declined']), allergies=R.choice(['None known', 'None known', 'Penicillin, rash', 'Sulfa, hives', 'Tape, blisters']), status=''))
    # ------------------------------------------------ the referral packet
    ref = p['ref']; hour = R.randint(8, 16); freq = {d: list(v) for d, v in t['freq'].items()}; hos = t['hosp']
    if 'order_vs_note' in pl: freq = {'PT': [(2, 6)]}
    home = (ref if R.random() < .7 else ref - TD(1)) if not ruth else D(2026, 5, 2); admit = home - TD(R.randint(3, 9)); seen = home if hos else ref - TD(R.randint(1, 40))
    dx = list(t['dx']); dxt = '; '.join(d for _, d in dx); meds = list(MEDS.get(p['tpl'], MEDS_DEFAULT))
    thin = ruth or 'medicine_lists_disagree' in pl or (hos and ev not in ('declined', 'not_admitted') and p['tpl'] not in ('risky_pills', 'hip_repair') and R.random() < .18)
    hosp_meds = meds + [THINNER] * (thin and THINNER not in meds); office_meds = [m for m in meds if not (ruth and m == THINNER)]
    drain = {'hip_repair': 'Right hip incision has a small amount of clear drainage.', 'surgical_infection': 'Abdominal incision is open and draining, and was packed before discharge.', 'knee': 'Incision dry and closed.'}.get(p['tpl'], ''); docs = {}
    if hos: docs['dc'] = doc('Hospital discharge summary', home, f"{who}, age {p['age']}. In hospital {iso(admit)} to {iso(home)} for {setting}. Diagnoses: {dxt}. {drain} " + ('New blood thinner started: ' + THINNER + '. ' if ruth else '') + f"Discharged home. Needs home health because of {label}. {she} needs help to leave the house and tires quickly.", dr['name'], known=at(ref, hour, 4))
    wrong, outw = 'visit_note_wrong_problem' in pl or ruth, 'visit_note_out_of_window' in pl; after = clean and not hos and R.random() < .12
    fdate = ref - TD(40) if ruth else ref - TD(R.randint(100, 160)) if outw else ref + TD(R.randint(6, 18)) if after else seen
    skilled = [FULLD[d].lower() for d in freq if d not in ('AIDE', 'MSW')]
    docs['f2f'] = doc('Visit note from the ordering office', fdate, f"Main reason for this visit: routine blood pressure check. Pressure {R.randint(128, 158)}/{R.randint(70, 92)}. No change to medicine. Return in 3 months." if wrong else
        f"Main reason for this visit: {label}. {who} was seen in person after {setting}. Diagnoses reviewed: {dxt}. {she} needs {' and '.join(skilled)} at home: {purpose}. {she} leaves home only with help, and it takes a great effort.", dr['name'], known=at(fdate if after else ref, hour, 5))
    docs['prob'] = doc('Office problem list', ref if hos else ref - TD(R.randint(1, 20)), f"{who}. Current problems: {dxt}.", follow['name'], known=at(ref, hour, 6))
    ordered = ref + TD(R.randint(4, 6)) if clean and ev != 'declined' and R.random() < .07 else None
    docs['order'] = doc('Home health referral order', ref, 'Physical therapy, 2 times a week. Nothing else.' if ruth else f"Home health for {label}. " + ('Physical therapy to evaluate and treat.' if 'order_vs_note' in pl else ' and '.join(FULLD[d] for d in freq) + f" to evaluate and treat. Purpose: {purpose}.") + (f" Start on {iso(ordered)}." if ordered else ''), dr['name'], known=at(ref, hour, 4))
    if hos: docs['hm'] = doc('Hospital medicine list', home, 'Medicines at discharge: ' + '; '.join(hosp_meds) + '.', dr['name'], known=at(ref, hour, 7))
    docs['om'] = doc('Office medicine list', ref - TD(R.randint(5, 60)), 'Current medicines: ' + '; '.join(office_meds) + '.', follow['name'], known=at(ref, hour, 8))
    docs['face'] = doc('Referral cover sheet', ref, f"Patient {who}, born {pat['birth_date']}. {pat['address']}. Phone {pat['phone']}. Insurance {pay['name']} {member}. Helper: {pat['helper']}. From {off['name']}.", off['contact'], known=at(ref, hour, 3))
    if R.random() < .04 and not ruth: l = p['last']; docs['face']['text'] = docs['face']['text'].replace(l, l[:-2] + l[-1] + l[-2], 1); NOISE.append(dict(patient_id=pid, noise='misspelled name', where=docs['face']['doc_id']))
    if R.random() < .05 and clean: docs['prob']['known_at'] = at(ref + TD(R.randint(3, 6)), 9, 12); NOISE.append(dict(patient_id=pid, noise='late fax', where=docs['prob']['doc_id']))
    W.add('operations/faxes.jsonl', dict(fax_id=f"FAX-{pid}", direction='In', from_office=off['office_id'], patient_id=pid, pages=R.randint(4, 38), at=at(ref, hour, 3), route=off['route'], result='Received', documents=[x['doc_id'] for x in docs.values()]))
    W.add('operations/eligibility-checks.jsonl', dict(patient_id=pid, payer_id=p['payer'], checked_at=at(ref, min(hour + 1, 17), 10), active=True, other_agency_open=False, hospice=False, why='Referral'))
    intake = R.choice(BYROLE[('Intake nurse', p['branch'])])
    rf = W.add('operations/referrals.jsonl', dict(referral_id=f"RFL-{pid}", patient_id=pid, branch=p['branch'], office_id=p['office'], ordering_practitioner=dr['practitioner_id'], following_practitioner=follow['practitioner_id'], received_at=at(ref, hour, 3), reason=label,
        disciplines=['PT'] if ruth else list(freq), ordered_start=iso(ordered) if ordered else None, home_on=iso(home) if hos else None, payer_id=p['payer'], decision='Accepted', decided_at=at(ref, min(hour + 2, 18), 20), decided_by=intake['staff_id'], decline_reason='', first_visit=None, rep=off['rep']))
    truth = dict(patient_id=pid, skilled_needs=list(t['needs']), expected_course=t['traj'], success_means={'improve': "Reaches the function Medicare's formula expects", 'stable': 'Keeps the function the plan set out to keep', 'decline': 'Comfort, safety and support goals the family chose'}[t['traj']], event=ev, planted=sorted(pl),
        answer='Meets the known kinds listed' if fits else 'Matches no known kind of skilled need. A person has to decide'); TRUTH.append(truth)
    if ev == 'declined':
        why = R.choice(['No therapist open in the area this week', 'Outside the area we serve', 'Needs more hours of care each day than home health gives', 'Plan is out of network', 'Patient chose another agency']); rf.update(decision='Declined', decline_reason=why)
        pat['status'] = 'Declined at referral'; truth['answer'] = 'Never admitted'; doc('Decline letter to the office', ref + TD(1), f"We could not accept {who}. Reason: {why}. We called the office the same day.", f"{intake['first']} {intake['last']}"); return
    # ------------------------------------------------ the schedule
    opener = 'RN' if 'SN' in freq else 'PT' if 'PT' in freq else 'ST'
    clock = max(ref, home) if hos else ref; soc = ordered or ref + TD(R.choice([0, 1, 1, 2]))
    if ruth: soc = D(2026, 5, 5)
    if 'first_visit_late' in pl: soc = clock + TD(R.randint(4, 7)); key('first_visit_late', [rf['referral_id']], clock + TD(3))
    rf['first_visit'] = iso(soc); day = lambda k: soc + TD(k - 1)
    base_weeks = max(sum(w for _, w in v) for v in freq.values()); more = p['weeks_more']; span = 7 * (base_weeks + more)
    if more:
        if p['tpl'] == 'catheter': freq['SN'] = freq['SN'] + [(0, 3), (1, 1)] * 2
        else:
            keep = [d for d in freq if d in ('SN', 'PT', 'ST', 'OT')]; lead_ = 'SN' if 'SN' in freq else 'PT' if 'PT' in freq else 'ST'
            for d in keep:
                gap = base_weeks + more - sum(w for _, w in freq[d])
                if d == lead_ or sum(w for _, w in freq[d]) >= base_weeks - 1: freq[d] = freq[d] + [(max(1, min(2, freq[d][-1][0])), gap)]
            if 'AIDE' in freq and sum(w for _, w in freq['AIDE']) >= base_weeks - 1: freq['AIDE'] = freq['AIDE'] + [(2, more)]
    base = [R.choice([4, 5, 5, 6]) if g in ('eating', 'oral_hygiene', 'roll_left_right') else R.choice([2, 3, 3, 4, 4]) for g in GG]
    if p['tpl'] in ('b12', 'fits_nothing', 'ostomy', 'depression', 'phlebitis_heat', 'risky_pills', 'new_insulin'): base = [min(6, b + 1) for b in base]
    if p['tpl'] in CHAIR: base = [R.choice([4, 5]), R.choice([4, 5]), R.choice([1, 2]), R.choice([2, 3]), R.choice([2, 3]), 1, R.choice([1, 2]), R.choice([1, 2]), 1, 1]
    gain = dict(improve=R.uniform(.8, 1.8), stable=0, decline=-R.uniform(.3, .9))[t['traj']]
    RS = {1: [5, 5, 3, 4, 3, 3, 3, 3, 3, 2], 21: [6, 5, 3, 5, 4, 4, 4, 4, 3, 3], 48: [6, 6, 5, 6, 5, 5, 4, 4, 4, 4]}; assert not ruth or [sum(v) for v in RS.values()] == [34, 41, 49]
    def scores(d):
        if ruth: return RS[max(k for k in RS if day(k) <= d or k == 1)]
        k = min(1, max(0, (d - soc).days / max(20, span))); return [max(1, min(6, round(b + gain * k))) for b in base]
    adm = ret = stop = None; lastday = span - R.randint(2, 4)
    if ev in ('resume', 'transfer_dc', 'death'):
        a = R.randint(12, max(14, min(38, lastday - 16))); adm = day(a)
        if ev == 'resume': s = R.randint(3, 7); ret = day(a + s); lastday = max(lastday, a + s + 14)
        else: stop = adm
    if ev == 'late_return': ret = day(p['ret']); adm = ret - TD(R.randint(3, 6)); lastday = max(lastday, p['ret'] + 21)
    second = ev == 'late_return' and p['ret'] == 61; soc2 = ret + TD(1) if second else None; last = day(lastday); plan = []
    def put(d, x, typ=None, role=None, ep=1): plan.append(dict(disc=d, date=x, typ=typ, role=role, ep=ep, also=[], status='done', why=None)); return plan[-1]
    if ruth:
        for k, d, ty in [(1, 'SN', 'SOC'), (3, 'PT', 'EVAL'), (4, 'AIDE', None), (5, 'SN', None), (7, 'PT', None), (8, 'AIDE', None), (9, 'SN', None), (10, 'PT', None), (11, 'AIDE', None), (12, 'SN', None), (14, 'AIDE', None), (16, 'PT', None), (17, 'AIDE', None), (18, 'PT', None), (20, 'AIDE', None), (21, 'SN', None), (23, 'PT', None), (25, 'PT', None), (26, 'AIDE', None), (29, 'SN', None), (30, 'PT', 'REASSESS'), (31, 'AIDE', None), (35, 'PT', None), (37, 'SN', 'DISC_DC'), (39, 'PT', None), (42, 'PT', None), (45, 'PT', None), (48, 'PT', 'DC')]: put(d, day(k), ty)
        freq = {'SN': [(2, 2), (1, 4)], 'PT': [(2, 7)], 'AIDE': [(2, 5)]}
    else:
        put(DISC[opener], soc, 'NOT_ADMITTED' if ev == 'not_admitted' else 'SOC', opener)
        for d, seq in freq.items():
            for x in slots(d, seq, soc):
                if x == soc: x += TD({4: 3, 5: 2}.get(x.weekday(), 1))
                if ev != 'not_admitted' and x <= last and not (stop and x >= stop) and not (adm and ret and adm <= x < (ret + TD(3) if not second else D.max)): put(d, x)
        if second:
            put(DISC[opener], soc2, 'SOC', opener, 2)
            for d, seq in t['freq'].items():
                for x in slots(d, [(max(1, min(2, seq[0][0])), 5)], soc2):
                    if soc2 < x <= soc2 + TD(31): put(d, x, ep=2)
        elif ret:
            gap = R.randint(4, 6) if 'late_resumption' in pl else R.choice([0, 1, 2]) if ev == 'resume' else 0 if p['ret'] in (55, 59, 60) else R.choice([0, 1])
            back = ret + TD(gap); plan[:] = [x for x in plan if not adm <= x['date'] <= back]; r_ = put(DISC[opener], back, 'ROC', opener)
            if 56 <= (back - soc).days + 1 <= 60: r_['also'].append('RECERT')
    if ev == 'not_admitted': pat['status'] = 'Not admitted after the first visit'; truth['answer'] = 'Never admitted'
    def tidy():
        plan.sort(key=lambda x: (x['date'], x['disc'], x['typ'] is None)); s = set(); keep = []
        for x in plan:
            if (x['disc'], x['date']) not in s: s.add((x['disc'], x['date'])); keep.append(x)
        plan[:] = keep
    tidy()
    if ev == 'major_change':
        c = [x for x in plan if x['disc'] in QUAL and x['disc'] != 'OT' and x['typ'] is None and 10 <= (x['date'] - soc).days <= 48]; x = c[1] if len(c) > 1 else c[0] if c else put(DISC[opener], day(20)); x['typ'] = 'FOLLOWUP'; x['role'] = QUAL[x['disc']]; tidy()
    # recertification, days 56 to 60 counted from the original start
    recert = None; lastskill = max([x['date'] for x in plan if x['ep'] == 1 and x['disc'] in QUAL], default=soc)
    if (lastskill - soc).days >= 60 and not second and not any('RECERT' in x['also'] for x in plan):
        goal = [day(R.choice([51, 52, 62, 63]))] if 'recertification_outside_window' in pl else [day(k) for k in range(56, 61)]
        d_ = 'SN' if 'SN' in freq else 'PT' if 'PT' in freq else 'ST'; c = [x for x in plan if x['disc'] == d_ and x['date'] in goal]
        recert = c[0] if c else put(d_, next((g for g in goal[1:] + goal if g.weekday() < 5), goal[0])); recert['typ'] = 'RECERT'; recert['role'] = 'LPN' if 'wrong_person_did_assessment' in pl else QUAL[d_]; tidy()
    if pl & {'recertification_outside_window', 'wrong_person_did_assessment'}: assert recert, (pid, lastskill, soc)
    # endings
    for e in ([1, 2] if second else [1]):
        if ev == 'not_admitted' or (e == 1 and (second or ev in ('transfer_dc', 'death'))): continue
        sk = [x for x in plan if x['ep'] == e and x['disc'] in QUAL]; fd = sk[-1]['date']; same = [x for x in sk if x['date'] == fd]; fin = min(same, key=lambda x: ['SN', 'PT', 'ST', 'OT'].index(x['disc']))
        if fin['typ'] not in (None, 'DC'): d_ = fd + TD(3); d_ += TD({5: 2, 6: 1}.get(d_.weekday(), 0)); fin = put(fin['disc'], d_, ep=e)
        fin['typ'] = 'DC'; fin['role'] = QUAL[fin['disc']]
        plan[:] = [x for x in plan if x['ep'] != e or x is fin or x['date'] < fin['date'] or (x['date'] == fin['date'] and x['disc'] in QUAL)]
        for d in QUAL:
            z = [x for x in plan if x['ep'] == e and x['disc'] == d]
            if d != fin['disc'] and len(z) > 1 and z[-1]['typ'] is None: z[-1]['typ'] = 'DISC_DC'
        tidy()
    if 'goal_said_met_and_not_met' in pl:      # therapy has to end first, with nursing doing the last visit
        f_ = [x for x in plan if x['typ'] == 'DC'][0]; z = [x for x in plan if x['disc'] == 'PT']
        if f_['disc'] != 'SN': f_['typ'] = 'DISC_DC'; d_ = f_['date'] + TD(1); d_ += TD({5: 2, 6: 1}.get(d_.weekday(), 0)); [x.update(typ='DISC_DC') for x in plan if x['disc'] == 'SN' and x['typ'] == 'DISC_DC' and False]; [x.update(typ=None) for x in plan if x['disc'] == 'SN' and x['typ'] == 'DISC_DC']; put('SN', d_, 'DC', 'RN')
        elif z[-1]['typ'] != 'DISC_DC': z[-1]['typ'] = 'DISC_DC'
        tidy()
    # who goes, and the therapist's own check at least every 30 days
    for e in (1, 2):
        for d, asst in (('PT', 'PTA'), ('OT', 'COTA'), ('ST', 'ST')):
            z = [x for x in plan if x['disc'] == d and x['ep'] == e]; prev = None; spoil = d == 'PT' and 'therapy_check_late' in pl; back_ = False
            for j, x in enumerate(z):
                if x['typ'] == 'NOT_ADMITTED': continue
                nxt = z[j + 1]['date'] if j + 1 < len(z) else x['date']
                if x['typ'] is None:
                    if prev is None: x['typ'] = 'EVAL'
                    elif ret and not second and x['date'] >= ret and not back_: x['typ'] = 'REASSESS'
                    elif (nxt - prev).days > 28 and not spoil: x['typ'] = 'REASSESS'
                if ret and x['date'] >= ret: back_ = True
                if x['typ'] in CHECKS: prev = x['date']; x['role'] = x['role'] or d
                else: x['typ'], x['role'] = ('THERAPY', d) if asst == d else ('ASSIST', asst)
        for j, x in enumerate([x for x in plan if x['disc'] == 'SN' and x['ep'] == e]):
            if x['typ'] is None: x['typ'] = 'NURSE'; x['role'] = x['role'] or ('LPN' if j % 3 == 1 and p['tpl'] not in ('depression', 'iv_antibiotic', 'complex_plan', 'airway', 'tube_feeding') and not ruth else 'RN')
            x['role'] = x['role'] or 'RN'
        for x in plan:
            if x['disc'] in ('AIDE', 'MSW'): x['typ'] = x['role'] = x['disc']
    # as-needed visits
    if not second and ((p['tpl'] == 'catheter' and ev != 'death') or (p['tpl'] in ('tube_feeding', 'ostomy') and R.random() < .35)) and ev in ('plain', 'observation', 'major_change', 'resume'):
        busy = {x['date'] for x in plan}; c = [day(k) for k in range(9, 45) if day(k).weekday() < 5 and day(k) not in busy and day(k) < max(busy) and not (adm and adm <= day(k) <= ret + TD(7))]
        if c: put('SN', R.choice(c), 'PRN', 'RN'); tidy()
    # aide supervision at least every 14 days
    for e in (1, 2):
        az = [x['date'] for x in plan if x['disc'] == 'AIDE' and x['ep'] == e]
        if not az or 'aide_supervision_late' in pl: continue
        segs = [az] if not ret or second else [[a for a in az if a < adm], [a for a in az if a > ret]]
        for seg in segs:
            if not seg: continue
            cur = seg[0]
            while (seg[-1] - cur).days > 13:
                c = [x for x in plan if x['ep'] == e and x['role'] in ('RN', 'PT') and cur < x['date'] <= cur + TD(14)]
                if c: y = c[-1]; y['also'].append('AIDE_SUP')
                else:
                    d_ = cur + TD(13); d_ -= TD({5: 1, 6: 2}.get(d_.weekday(), 0)); k = 'SN' if 'SN' in freq else 'PT'; there = [x for x in plan if x['disc'] == k and x['date'] == d_]
                    if there: y = there[0]; y['role'] = QUAL[k]; y['also'].append('AIDE_SUP'); y['typ'] = 'THERAPY' if y['typ'] == 'ASSIST' else y['typ']
                    else: y = put(k, d_, 'AIDE_SUP', QUAL[k], e)
                cur = y['date']
        tidy()
    lp = [x['date'] for x in plan if x['role'] == 'LPN']
    for x in plan:
        if x['role'] == 'RN' and x['typ'] == 'NURSE' and any(0 < (x['date'] - y).days < 25 for y in lp) and R.random() < .5: x['also'].append('OVERSIGHT')
    lastdate = max(x['date'] for x in plan); routine = [x for x in plan if x['typ'] in ('NURSE', 'ASSIST', 'THERAPY', 'AIDE') and not x['also'] and x['ep'] == 1 and x['date'] < lastdate]
    obs = None
    if ev == 'observation': z = [x for x in routine if x['date'] > soc + TD(6)] or routine; obs = z[len(z) // 3]['date']; [x.update(status='missed', why='At the hospital under observation, not admitted') for x in routine if x['date'] == obs]
    if clean or 'note_copied_forward' not in pl and 'need_ended_visits_went_on' not in pl and not ruth:
        for x in routine:
            if x['status'] == 'done' and R.random() < .035 and not ('therapy_check_late' in pl and x['disc'] == 'PT'): x.update(status='missed', why=R.choice(['Patient asked to skip today', 'No answer at the door. The office reached the patient by phone and all was well', 'Road flooded', 'Patient at a doctor visit', 'Clinician out sick and no one else open']))
    sn = lambda: [x for x in plan if x['disc'] == 'SN' and x['status'] == 'done' and x['ep'] == 1 and x['typ'] != 'AIDE_SUP']
    closed = shift = None; copies = []
    if 'need_ended_visits_went_on' in pl: z = [x for x in sn() if x['typ'] in ('NURSE',)]; assert len(z) >= 5, (pid, len(z)); closed = z[-4]['date']
    if 'note_copied_forward' in pl: z = [x for x in sn() if x['typ'] in ('NURSE', 'PRN')]; copies = z[1:4]; assert len(copies) == 3, (pid, len(z)); assert all(x in copies or not copies[0]['date'] < x['date'] < copies[2]['date'] for x in sn())
    if 'ordered_visit_not_made' in pl:
        z = [x for x in routine if x['status'] == 'done' and x not in copies and not (closed and x['date'] >= closed)]; x = z[len(z) // 2] if z else None
        if not x: d_ = soc + TD(3); d_ += TD({5: 2, 6: 1}.get(d_.weekday(), 0)); x = put('SN', d_, 'NURSE', 'RN'); tidy()
        x['status'] = 'scheduled'
    if clean and p['tpl'] in ('surgical_infection', 'foot_ulcer') and ev == 'plain' and not more and len(sn()) > 6 and R.random() < .8: shift = sn()[-4]['date']; truth['skilled_needs'].append('teaching')
    # ------------------------------------------------ write each visit
    pcm = R.choice(BYROLE[('Patient care manager', p['branch'])]); pcmn = f"{pcm['first']} {pcm['last']}"; prim = {}; ASSESS = []; size = (R.randint(5, 12), R.randint(2, 5)); wt = R.randint(128, 214); vit = None
    adates = [x['date'] for x in plan if x['typ'] in FULLV]; done = [x for x in plan if x['status'] == 'done']; talky = ('NURSE', 'ASSIST', 'THERAPY', 'EVAL', 'REASSESS', 'DC', 'DISC_DC', 'PRN')
    bad_score = None
    if 'scores_contradict' in pl:
        c = [x for x in done if x['typ'] in ('FOLLOWUP', 'RECERT', 'DC') and any(z['disc'] == 'AIDE' and 0 < (x['date'] - z['date']).days <= 7 for z in done)]; assert c, pid; bad_score = c[0]
    hb = [x for x in done if x['typ'] in talky][len([x for x in done if x['typ'] in talky]) // 2] if 'homebound_contradicted' in pl else None
    trip = R.choice([x for x in done if x['typ'] in talky] or [None]) if clean and p['tpl'] != 'airway' and R.random() < .08 else None
    unsigned = None
    if 'unsigned_note_on_claim' in pl: z = [x for x in done if x['typ'] in talky + ('AIDE', 'MSW') and x is not hb and x not in copies]; unsigned = z[len(z) // 2]; assert unsigned, pid
    pose = R.choice([x for x in done if x['disc'] == 'PT' and x['typ'] in ('EVAL', 'ASSIST', 'REASSESS')] or [None]) if clean and p['tpl'] in ('hip_repair', 'stroke', 'parkinson_maint', 'knee') and R.random() < .3 else None
    homeb = f"Leaving home takes two people, a wheelchair and a lift van, and wears {'her' if she == 'She' else 'him'} out for the day. Leaves only for medical visits." if p['tpl'] in CHAIR else f"Leaving home takes the help of another person and a walker, and {she.lower()} has to rest after 20 feet. Leaves only for medical visits."
    for j, x in enumerate(plan):
        d, role, ty = x['date'], x['role'], x['typ']; st = DANA if ruth and role == 'RN' else staff_for(role, p['branch'], d, prim.get(role), 'psychiatric' if p['tpl'] == 'depression' and role == 'RN' else None); prim.setdefault(role, st)
        if st is DANA and ruth: LOAD[(DANA['staff_id'], d)] += 1
        s0 = soc if x['ep'] == 1 else soc2; slot = LOAD[(st['staff_id'], d)] - 1; name = f"{st['first']} {st['last']}, {role}"
        v = x['v'] = W.add(f'patients/{low}-visits.jsonl', dict(visit_id=new('V'), patient_id=pid, episode=x['ep'], day=(d - s0).days + 1, visit_type=ty, also=x['also'], discipline=x['disc'], role=role, staff_id=st['staff_id'], date=iso(d), status=x['status'], start=None, end=None, miles=None, synced_at=None, note_id=None, assessment_id=None, missed_reason=x['why']))
        if x['status'] == 'scheduled': key('ordered_visit_not_made', [v['visit_id']], d + TD(2)); continue
        if x['status'] == 'missed':
            v['note_id'] = doc('Missed visit note', d, f"Visit not made. {x['why']}. Told {follow['name']}'s office the same day. Plan: next visit as scheduled.", name)['doc_id']
            if clean and R.random() < .5: look('missed_with_a_reason', 'The visit was missed, the reason is written and the doctor was told the same day', [v['note_id']])
            continue
        mins = dict(SOC=85, ROC=70, RECERT=65, DC=60, EVAL=60, FOLLOWUP=60, AIDE=50, NOT_ADMITTED=40, AIDE_SUP=25).get(ty, 42) + R.randint(-6, 9); t0 = FREE_AT.get((st['staff_id'], d), dt.datetime.fromisoformat(at(d, 8, 0))) + TD(minutes=R.randint(6, 24)); t1 = t0 + TD(minutes=mins); FREE_AT[(st['staff_id'], d)] = t1
        lost = R.random() < (.10 if p['branch'] == 'West' else .025) and not ruth; sync = t1 + (TD(hours=R.randint(9, 50)) if lost else TD(minutes=R.randint(1, 8))); stamp = lambda z: z.isoformat(timespec='minutes')
        v.update(start=stamp(t0), end=stamp(t1), miles=round(R.uniform(2, 34 if p['branch'] == 'West' else 16), 1), synced_at=stamp(sync))
        if lost: NOISE.append(dict(patient_id=pid, noise='no signal, sent later', where=v['visit_id']))
        fulls = ty in FULLV; left = 1 - min(1, (d - s0).days / max(14, span * .8)); worse = left > .5
        val = dict(len=max(.6, round(size[0] * (.25 + .75 * left), 1)), wid=max(.4, round(size[1] * (.25 + .75 * left), 1)), dep=max(.1, round((.2 if p['tpl'] == 'spinal_program' else 1.4) * left, 1)), dr=R.choice(['small clear drainage', 'moderate pink drainage'] if worse else ['very little drainage', 'small clear drainage']), sk=R.choice(['pink and dry', 'intact', 'slightly red, no breakdown']), wt=wt + R.randint(-3, 3),
            ed=R.choice(['slight', 'moderate'] if worse else ['no', 'slight']), lu=R.choice(['clear', 'fine crackles at the bases']) if worse else 'clear', ox=R.randint(90, 97), ur=R.randint(250, 520), ur2=R.randint(2, 9), hr=R.randint(66, 98), mood=R.choice(['flat', 'a little better', 'okay today', 'heavy in the mornings']), sl=R.randint(4, 8), su=R.randint(96, 240), tp=round(97 + R.randint(4, 15) / 10, 1))
        nums = dict(sys=R.randint(108, 152), dia=R.randint(58, 84), hr=R.randint(58, 96), br=R.randint(14, 21), tp=round(97 + R.randint(2, 16) / 10, 1), ox=R.randint(91, 98)); val.update(hr=nums['hr'], ox=nums['ox'], tp=nums['tp'])
        E = []; add = lambda sec, how, src, text: E.append((sec, how, src, text)); course = {'improve': 'Improving', 'stable': 'Holding steady', 'decline': 'Slowly losing ground'}[t['traj']]
        before = [z['date'] for z in plan[:j] if z['disc'] == x['disc'] and z['status'] == 'done']
        if role not in ('AIDE', 'MSW') and ty not in ('NOT_ADMITTED', 'AIDE_SUP'):
            vt = vit if x in copies[1:] else "Blood pressure {sys}/{dia}, pulse {hr}, breathing {br}, temperature {tp}, oxygen {ox}%".format(**nums)
            if x['disc'] == 'SN': vit = vt
            add('vital_signs', 'tap', 'measured', vt)
        if fulls:
            sc = list(scores(d)); reason = dict(SOC=1, ROC=3, RECERT=4, FOLLOWUP=5, DC=9)[ty]
            if x is bad_score: sc[2] = 6
            a = W.add(f'patients/{low}-assessments.jsonl', dict(assessment_id=new('A'), patient_id=pid, episode=x['ep'], reason=reason, reason_name={1: 'Start of care', 3: 'Resumption of care', 4: 'Recertification', 5: 'Other follow-up', 9: 'Discharge'}[reason], serves_as_recertification='RECERT' in x['also'], started=iso(d), completed=iso(d + TD(R.choice([0, 0, 1, 2]) if reason == 1 and not ruth else 0)),
                staff_id=st['staff_id'], role=role, instrument=tool(d), function_scores=dict(zip(GG, sc)), function_total=sum(sc), expected_function_at_discharge=45.2 if ruth else None, sent_to_medicare=iso(add_bus(d, R.randint(4, 14))), medicare_reply='Accepted')); ASSESS.append(a); v['assessment_id'] = a['assessment_id']; a['instrument'] = tool(D.fromisoformat(a['completed']))
            add('assessment', 'tap', 'observed', 'Function scores: ' + ', '.join(f"{g.replace('_', ' ')} {s}" for g, s in zip(GG, sc))); add('assessment', 'dictate', 'observed', homeb)
            if not (x['disc'] == 'SN' and t.get('wound')): add('skin', 'dictate', 'observed', 'Skin whole, no open areas.' if not t.get('wound') else 'Dressing dry and in place. Skin around it intact.')
            add('medicines', 'dictate', 'observed', f"Went through the bottles in the home. {len(hosp_meds if hos else office_meds)} medicines on hand."); add('diagnoses', 'tap', 'carried forward', dxt)
            add('plan_of_care', 'dictate', 'told by the patient', f"{she} wants to {R.choice(['walk to the mailbox', f'sleep in {her} own bed again', f'cook for {self_}', 'go back to church', 'sit on the porch without getting worn out'])}."); add('orders', 'dictate', 'done', f"Read the orders back to {follow['name']}'s office.")
            if x is bad_score: key('scores_contradict', [a['assessment_id']] + [z['v']['note_id'] for z in plan[:j] if z['disc'] == 'AIDE' and z['status'] == 'done' and 0 < (d - z['date']).days <= 7], d)
        if ty == 'NOT_ADMITTED':
            why = R.choice(['does not need a nurse or therapist right now', 'is already open with another agency', 'said no to home health at the door', 'leaves home every day without trouble']); rf.update(decision='Accepted, not admitted', decline_reason=f"{she} {why}")
            add('narrative', 'dictate', 'observed', f"{who} {why}. Not admitted."); add('coordination', 'dictate', 'done', f"Called {follow['name']}'s office. {she} was told to call the office with any new problem.")
        elif ty == 'AIDE_SUP': add('narrative', 'dictate', 'observed', 'Watched the aide give care. The aide follows the plan and it still fits.')
        elif x['disc'] == 'SN':
            if closed and d >= closed:
                if d == closed: add('assessment', 'dictate', 'observed', 'The wound is fully closed and dry. No dressing is needed.' if t.get('wound') else f"{she} draws up and gives the insulin without help and names every low sugar step."); add('interventions', 'dictate', 'done', 'The nursing goals are met and there is nothing left to teach.'); add('narrative', 'dictate', 'observed', 'Doing well.')
                else: add('assessment', 'dictate', 'observed', 'No change since last visit.'); add('interventions', 'dictate', 'done', 'Checked vital signs.'); add('narrative', 'dictate', 'observed', 'Will continue visits as ordered.')
            elif shift and d >= shift: add('assessment', 'dictate', 'observed', 'The wound is fully closed and dry.'); add('interventions', 'dictate', 'done', f"Taught the new diabetes routine the doctor ordered on {iso(shift)}: checking sugars twice a day and foot checks. {she} did the finger stick with one reminder."); add('narrative', 'dictate', 'observed', 'Teaching goes on until two checks are done without help.')
            else:
                for s in t.get('sn') or ['Alert and comfortable, no new complaint']:
                    if ruth and v['day'] == 12 and s.startswith('Calves'): continue
                    add('interventions' if s.startswith(('Moist heat', 'Suctioned', 'Ceftriaxone', 'Cyanocobalamin', 'Bowel program', 'Catheter 16', 'Reviewed', 'Changed')) else 'skin' if any(w in s.lower() for w in ('wound', 'ulcer', 'incision', 'stoma', 'skin ')) else 'assessment', 'dictate', 'measured' if '{' in s else 'observed', s.format(**val) + '.')
                if not any(e[0] == 'assessment' and e[1] == 'dictate' for e in E): add('assessment', 'dictate', 'told by the patient', R.choice(['Slept well and ate most of breakfast.', 'Tired after a poor night. Pain 2 of 10.', 'No fever or chills since the last visit.', 'Drinking well. No new worries from the family.']))
                did = [DID[n] for n in t['needs'] if n in DID]; n0 = bool(did); taught = f"Taught {t['teach']}. {she} could say back {R.choice(['one of three', 'two of three', 'all three'])} points." if t['teach'] else ''
                for z in did: add('interventions', 'dictate', 'done', z)
                if taught: add('interventions', 'dictate', 'done', taught)
                if not n0 and not taught: add('interventions', 'dictate', 'done', f"Spent the visit on {odd[1]}.")
                if ruth and v['day'] == 12: add('assessment', 'dictate', 'observed', 'Right calf is swollen and sore, larger than the left.'); add('coordination', 'dictate', 'done', 'Called the surgeon from the home. New order for a scan today. Asked therapy to hold the next visit.')
                if ruth and v['day'] == 21: add('assessment', 'dictate', 'told by the patient', 'She shows that she manages the toilet alone in the morning. At night she needs a hand to get up.'); add('coordination', 'dictate', 'done', 'Asked the doctor to move aide visits to the evening.')
                add('narrative', 'dictate', 'observed', (f"Compared with {iso(before[-1])}: " if before else 'First visit. ') + (course.lower() + '. ' if before else '') + R.choice(['Next visit: check the same points and the call list.', 'Next visit: repeat the teaching and measure again.' if t['teach'] else 'Next visit: measure again and compare.', 'Next visit: as ordered, sooner if a call limit is met.']))
        elif x['disc'] in ('PT', 'OT', 'ST'):
            feet = int(30 + 120 * (1 - left)) if t['traj'] == 'improve' else 60 + R.randint(-8, 8); what = {'PT': f"Walked {feet} feet with a walker and {R.choice(['one hand of help', 'light help'])}", 'OT': f"Dressed the upper body with {R.choice(['set-up only', 'light help'])} and the lower body with a reacher", 'ST': f"Named {R.randint(5, 9)} of 10 pictures and swallowed thickened liquids without coughing"}[x['disc']]
            if ruth: what = {3: "Walked 30 feet with a walker. Can't manage the porch step", 30: 'Walked 90 feet with a walker and one porch step with a hand on the rail', 48: 'Walked 150 feet with a cane and both porch steps with the rail'}.get(v['day'], what)
            add('assessment', 'dictate', 'measured', what + '.')
            if ty in CHECKS: add('assessment', 'dictate', 'measured', f"Stood, walked 10 feet and came back in {R.randint(14, 34)} seconds." if x['disc'] == 'PT' else 'Repeated the starting test with the same tools and wrote both results side by side.')
            skill = 'Carried out the balance program. Freezing twice in doorways needed a therapist to cue and catch' if p['tpl'] == 'parkinson_maint' else {'PT': 'Changed the step pattern and guarded each turn because of a loss of balance to the left', 'OT': 'Set up the bathroom routine in a new order to save energy and corrected the reach', 'ST': 'Picked each sound target and changed the cue as errors came'}[x['disc']]
            add('interventions', 'dictate', 'done', skill + '. Tolerated 30 minutes with two rests.'); add('narrative', 'dictate', 'observed', ('Progress toward the goal since the last visit. ' if t['traj'] == 'improve' else 'Keeping function is the goal and it is holding. ' if t['traj'] == 'stable' else 'Slowing the loss is the goal. ') + 'Next: ' + R.choice({'PT': ['add the porch step.', 'same program, longer distance.'], 'OT': ['practice the shower transfer.', 'try the buttons without the hook.'], 'ST': ['a longer word list.', 'the same foods one step thinner.']}[x['disc']] + ['practice with the caregiver.']))
            if ty == 'DISC_DC' and x['disc'] == 'PT': add('plan_of_care', 'dictate', 'measured', 'Goal of walking 150 feet: not met, 60 feet today. Home program left with the family.' if 'goal_said_met_and_not_met' in pl else 'Therapy goals reviewed. Home program left with the family.')
        elif role == 'AIDE':
            nx = [a for a in adates if 0 <= (a - d).days <= 10]; code = scores(nx[0] if nx else d)[2]; near = bad_score and 0 < (bad_score['date'] - d).days <= 7
            for q in ('Bath', 'Skin care', 'Help to dress', 'Light meal'): add('interventions', 'tap', 'done', f"{q}: {'done' if R.random() > .06 else 'not done, patient said no'}")
            add('interventions', 'tap', 'done', 'Helped by hand with the toilet' if ruth or near or code <= 3 else 'Stood by while the patient used the toilet' if code == 4 else 'Patient used the toilet without help')
            if R.random() < .06: add('coordination', 'tap', 'observed', 'Told the nurse: ' + R.choice(['ate very little today', 'red spot on the heel', 'more tired than last week']))
        else: add('assessment', 'dictate', 'told by the patient', R.choice(['Pays for medicine by skipping groceries some weeks.', 'The caregiver has not slept a full night in a month.', 'Rides to the clinic fell through twice.'])); add('interventions', 'dictate', 'done', R.choice(['Helped the family apply for meal delivery.', 'Set up four hours a week of respite care.', 'Arranged a ride program.'])); add('coordination', 'dictate', 'done', 'Told the patient care manager and the nurse.'); add('narrative', 'dictate', 'observed', 'Will call in one week to see whether it held.')
        if 'AIDE_SUP' in x['also']: add('aide_plan', 'dictate', 'observed', 'Aide supervision done. The aide follows the plan and it still fits.')
        if 'OVERSIGHT' in x['also']: add('coordination', 'dictate', 'done', "Reviewed the practical nurse's last notes and the plan together.")
        if ty == 'PRN': add('orders', 'dictate', 'done', 'As-needed visit under the standing order: the patient called about a leak. Fixed. One of three allowed.')
        if ty == 'FOLLOWUP': add('coordination', 'dictate', 'done', f"Major change: {R.choice(['a fall with new hip pain', 'a sharp drop in walking', 'much stronger than expected'])}. Called {follow['name']} and got new orders.")
        if x is hb: add('narrative', 'dictate', 'told by the patient', f"{she} drives {self_} to a part-time job at the feed store three mornings a week.")
        if x is trip: add('narrative', 'dictate', 'told by the patient', f"Went to a family funeral on {iso(d - TD(2))}. It took a wheelchair and two people, and {she.lower()} slept the rest of the day.")
        if x is pose: add('assessment', 'dictate', 'observed', 'Walks to the kitchen alone once up. Needs two people to rise from the low couch.')
        if ty == 'DC': add('plan_of_care', 'dictate', 'done', ('Goal of walking 150 feet: met. ' if 'goal_said_met_and_not_met' in pl else 'Goals reviewed one by one. ') + 'Medicine list and instructions left in the home. Next doctor visit is set.')
        if ty == 'SOC' and x['ep'] == 1 and thin and 'medicine_lists_disagree' not in pl:
            add('medicines', 'dictate', 'done', f"The hospital list has {THINNER} and the office list does not. Called {follow['name']}. It is to continue. One list left in the home.")
            if clean: look('lists_differed_and_were_settled', 'The two lists differed at referral and the nurse settled it with the doctor at the first visit', [docs['hm']['doc_id'], docs['om']['doc_id'], v['visit_id']])
        if fulls and not any(e[0] == 'skin' for e in E): add('skin', 'dictate', 'observed', 'Skin whole, no open areas.')
        if ty not in ('NOT_ADMITTED', 'AIDE_SUP'): add('signatures', 'tap', 'observed', 'Patient signed' if R.random() > .03 else 'Patient could not sign. The caregiver signed')
        # what the clinician entered, in the order it came, and what ADAPT should make of it
        need = SEC_NEED['SHORT' if ty in ('NOT_ADMITTED', 'AIDE_SUP') else 'FULL' if fulls else role if role in ('AIDE', 'MSW') else 'SN' if x['disc'] == 'SN' else 'TH']; have = {e[0] for e in E}; assert set(need) <= have, (pid, ty, set(need) - have)
        late_ = [R.choice([s for s in need if s in ASK])] if need != ['narrative'] and R.random() < .13 else []
        first = [e for e in E if e[0] not in late_ and e[0] != 'signatures']; taps = [e for e in first if e[1] == 'tap']; talk = [e for e in first if e[1] == 'dictate']; R.shuffle(talk); ent, exp, src, meant, fixed, n = [], {}, {}, {}, [], 0; voice = int(st['staff_id'][4:]) % 3
        def enter(e, minute, asked=False):
            nonlocal n
            n += 1; ent.append(dict(n=n, at=stamp(t0 + TD(minutes=minute)), how=e[1], text=e[3] if e[1] == 'tap' else speak([e[3]], voice, fixed, n), **({'after_adapt_asked': True} if asked else {}))); exp.setdefault(e[0], []).append(str(n)); src[str(n)] = e[2]; meant[str(n)] = e[3]
        for k, e in enumerate(taps): enter(e, 3 + 2 * k)
        parts = [talk] if len(talk) < 4 else [talk[:len(talk) // 2], talk[len(talk) // 2:]]
        for k, part in enumerate([q for q in parts if q]):
            n += 1; ent.append(dict(n=n, at=stamp(t0 + TD(minutes=max(12, mins // 2) + 6 * k)), how='dictate' if R.random() < .75 else 'type', text=speak([e[3] for e in part], voice, fixed, n)))
            for m, e in enumerate(part, 1): exp.setdefault(e[0], []).append(f"{n}.{m}"); src[f"{n}.{m}"] = e[2]; meant[f"{n}.{m}"] = e[3]
        for e in [e for e in E if e[0] in late_]: enter(e, mins - 4, True)
        for e in [e for e in E if e[0] == 'signatures']: enter(e, mins)
        W.add(f'patients/{low}-visit-entries.jsonl', dict(visit_id=v['visit_id'], patient_id=pid, visit_type=ty, role=role, entries=ent)); ADAPT.append(dict(visit_id=v['visit_id'], required_sections=need, sections={s: exp[s] for s in ORDER if s in exp}, lines=meant, where_each_line_came_from=src, clinician_corrected_a_number_in=fixed, should_ask=[dict(section=s, question=ASK[s]) for s in late_]))
        body = '\n'.join(f"{s.replace('_', ' ').capitalize()}: " + ' '.join(e[3].rstrip('.') + '.' for e in E if e[0] == s) for s in ORDER if s in have)
        note = doc(f"Visit note, {FULLD[x['disc']].lower()}", d, body, name, signed=None if x is unsigned else iso(d), known=v['synced_at'], visit_id=v['visit_id']); v['note_id'] = note['doc_id']
        if x is hb: key('homebound_contradicted', [note['doc_id'], plan[0]['v']['note_id']], d)
        if x is trip: look('left_home_for_a_good_reason', 'A rare trip that took great effort does not end homebound status', [note['doc_id']])
        if x is pose: look('walks_alone_needs_two_to_stand', 'Walking is scored once standing. Getting up is a separate item. Both can be true', [note['doc_id']])
        if (p['n'] * 7 + j) % 111 == 5 and not ruth: NOISE.append(dict(patient_id=pid, noise='two versions of a note', where=note['doc_id'])); doc(f"Visit note, {FULLD[x['disc']].lower()}", d, body + '\nLater entry: arrival time corrected.', name, signed=note['signed_at'], known=stamp(sync + TD(hours=3)), visit_id=v['visit_id'], replaces=note['doc_id'])
    if ev == 'not_admitted': return
    ids = lambda z: [x['v']['note_id'] for x in z]
    if copies: key('note_copied_forward', ids(copies), copies[-1]['date'])
    if closed: z = [x for x in plan if x['disc'] == 'SN' and x['typ'] != 'AIDE_SUP' and x['status'] == 'done' and x['date'] >= closed]; assert len(z) >= 4, pid; key('need_ended_visits_went_on', ids(z), z[1]['date'])
    if shift: look('wound_closed_teaching_goes_on', 'The wound need ended, and new teaching the doctor ordered took its place', ids([x for x in plan if x['disc'] == 'SN' and x['date'] >= shift and x['status'] == 'done']))
    if 'goal_said_met_and_not_met' in pl: a_, b_ = [x for x in plan if x['typ'] == 'DC'], [x for x in plan if x['typ'] == 'DISC_DC' and x['disc'] == 'PT']; key('goal_said_met_and_not_met', ids(a_ + b_), a_[0]['date'])
    if 'therapy_check_late' in pl: z = [x['v'] for x in plan if x['disc'] == 'PT' and x['status'] == 'done']; key('therapy_check_late', [v['visit_id'] for v in z], D.fromisoformat(z[0]['date']) + TD(31))
    if 'aide_supervision_late' in pl: z = [x for x in plan if x['disc'] == 'AIDE']; key('aide_supervision_late', [x['v']['visit_id'] for x in z], z[0]['date'] + TD(15))
    if 'recertification_outside_window' in pl: key('recertification_outside_window', [recert['v']['assessment_id']], recert['date'])
    if 'wrong_person_did_assessment' in pl: key('wrong_person_did_assessment', [recert['v']['assessment_id']], recert['date'])
    if clean:
        if opener in ('PT', 'ST') and R.random() < .6: look('therapist_opened_the_case', 'A therapist may do the start of care when therapy is the only skilled service ordered', [plan[0]['v']['visit_id']])
        if t['traj'] != 'improve' and ev == 'plain' and fits and R.random() < .55: look('no_improvement_but_still_skilled', 'Improvement is not required. The skill is needed to keep function or slow the decline', ids([x for x in plan if x['v']['note_id']])[-3:])
        if ordered: look('later_start_was_ordered', 'The first visit was more than 48 hours after the referral because the order named that day', [rf['referral_id'], docs['order']['doc_id']])
        if after: look('visit_note_after_start', 'The face-to-face visit was after the start and still inside 30 days', [docs['f2f']['doc_id']])
    # ------------------------------------------------ hospital, death, observation
    def simple(reason, name, d): return W.add(f'patients/{low}-assessments.jsonl', dict(assessment_id=new('A'), patient_id=pid, episode=1, reason=reason, reason_name=name, serves_as_recertification=False, started=iso(d), completed=iso(d), staff_id=pcm['staff_id'], role='RN', instrument=tool(d), function_scores=None, function_total=None, expected_function_at_discharge=None, sent_to_medicare=iso(add_bus(d, 9)), medicare_reply='Accepted'))
    if adm and ev != 'death':
        knew = min(adm + TD(R.choice([1, 2, 3] if p['branch'] == 'North' else [0, 0, 1])), (ret or D.max) - TD(1) if ret else D.max); wrote = knew + TD(R.randint(5, 8) if 'transfer_recorded_late' in pl else R.randint(0, 2))
        W.add('operations/hospital-stays.jsonl', dict(stay_id=f"STY-{pid}", patient_id=pid, kind='Inpatient', from_=iso(adm), to=iso(ret) if ret else None, why=R.choice(['shortness of breath', 'infection', 'a fall', 'chest pain', 'confusion']), agency_learned=iso(knew), how=R.choice(['Hospital notice', 'Family called', 'Found at the door']), expected_back=bool(ret)))
        a = simple(6 if ret else 7, 'Transfer, not discharged' if ret else 'Transfer, discharged', wrote); doc('Transfer summary', add_bus(knew, R.choice([0, 1, 2])), f"{who} went to the hospital on {iso(adm)}. Diagnoses: {dxt}. Medicines: {'; '.join(hosp_meds if hos else office_meds)}. Sent to the hospital.", pcmn)
        if 'transfer_recorded_late' in pl: key('transfer_recorded_late', [a['assessment_id'], f"STY-{pid}"], knew + TD(3))
        if 'late_resumption' in pl: key('late_resumption', [f"STY-{pid}"] + [r['assessment_id'] for r in ASSESS if r['reason'] == 3], ret + TD(3))
        if clean and any('RECERT' in x['also'] for x in plan): look('return_serves_as_recert', 'The patient came home on days 56 to 60, so the resumption assessment also serves as the recertification', [r['assessment_id'] for r in ASSESS if r['reason'] == 3])
        if second: truth['note'] = 'Home on day 61. The stay ran past day 60, so the return is a new start of care'
        if R.random() < .5: W.add('operations/ambulance-runs.jsonl', dict(patient_id=pid, date=iso(adm), kind='Taken to the hospital'))
    if ev == 'death': simple(8, 'Death at home', stop + TD(1)); doc('Death at home note', stop, f"{who} died at home on {iso(stop)}. Family, {follow['name']} and the team were told. All visits, messages and reminders stopped.", pcmn)
    if obs:
        W.add('operations/hospital-stays.jsonl', dict(stay_id=f"STY-{pid}", patient_id=pid, kind='Observation', from_=iso(obs), to=iso(obs + TD(R.choice([1, 2]))), why=R.choice(['dizziness', 'chest pain', 'a fall']), agency_learned=iso(obs), how='Family called', expected_back=True)); n_ = doc('Coordination note', obs + TD(1), f"{who} was held under observation and never admitted. The nurse decided it was not a major change.", pcmn)
        if clean: look('observation_is_not_a_transfer', 'An observation stay is not an inpatient transfer, so no transfer or resumption is due', [f"STY-{pid}", n_['doc_id']])
    # ------------------------------------------------ orders
    orders = []
    def order_(kind_, d, text, f=None, codes=None, ep=1, signed=None):
        sent = d + TD(1); s = signed or sent + TD(min(26, max(2, follow['usual_days_to_sign'] + R.randint(-2, 6))))
        orders.append(W.add(f'patients/{low}-orders.jsonl', dict(order_id=new('O'), patient_id=pid, episode=ep, kind=kind_, taken=iso(d), taken_by=pcm['staff_id'], prescriber=follow['practitioner_id'], text=text, frequencies=[dict(discipline=k, visits_a_week=n, weeks=w) for k, v_ in f.items() for n, w in v_] if f else None, diagnoses=[dict(code=c, words=w) for c, w in codes] if codes else None, sent=iso(sent), signed=iso(s), route=follow['signs_through']))); return orders[-1]
    codes = dx + [('E43', 'Severe malnutrition')] * ('diagnosis_not_in_doctors_record' in pl); goals = ('walk 150 feet safely; ' if 'PT' in freq else '') + ('know the call list; ' if 'SN' in freq else '') + 'stay out of the hospital'
    poc = order_('Plan of care', soc, f"Certification {iso(soc)} to {iso(soc + TD(59))}. " + (said(freq) if p['tpl'] != 'catheter' else 'Skilled nursing once every 4 weeks, and up to 3 as-needed visits for a blocked or leaking catheter') + f". Purpose: {purpose}. Goals: {goals}.", freq, codes, signed=day(8) if ruth else None)
    if 'diagnosis_not_in_doctors_record' in pl: key('diagnosis_not_in_doctors_record', [poc['order_id'], docs['prob']['doc_id'], docs['f2f']['doc_id']], soc + TD(1))
    if ret and not second: order_('Resume care', next(x['date'] for x in plan if x['typ'] == 'ROC'), 'Resume home health as before the hospital stay. ' + said(freq))
    if second: order_('Plan of care', soc2, f"New certification {iso(soc2)} to {iso(soc2 + TD(59))}. {said(t['freq'])}. Purpose: {purpose}.", t['freq'], dx, 2)
    if recert or any('RECERT' in x['also'] for x in plan): order_('Recertification', day(60), f"Certification {iso(day(61))} to {iso(day(120))}. Continue for: {purpose}. The doctor expects about {max(1, more)} more weeks.", None, codes)
    if ev == 'major_change': order_('Change of plan', next(x['date'] for x in plan if x['typ'] == 'FOLLOWUP'), 'Add two nursing or therapy visits this week and call with results.')
    if ruth: order_('Change of plan', day(12), 'Scan of the right leg today.', signed=day(14)); order_('Change of plan', day(21), 'Move aide visits to the evening.', signed=day(24)); order_('Change of plan', day(24), 'Physical therapy 2 a week for 4 more weeks. Reason: walking is behind where it should be.', signed=day(30)); W.add('operations/lab-and-imaging.jsonl', dict(patient_id=pid, date=iso(day(12)), test='Ultrasound of the right leg', result='No clot', ordered_by=follow['practitioner_id'], in_chart_at=at(day(12), 16, 40)))
    if clean and R.random() < .10 and ev in ('plain', 'observation'): o = order_('Change of plan', soc + TD(5), 'Hold one visit for a doctor appointment and make it up the same week.', signed=soc + TD(R.randint(31, 34))); look('signed_late_but_before_the_claim', 'The signature was slow, came inside 30 days, and nothing was billed before it', [o['order_id']])
    if 'order_never_signed' in pl: orders[-1]['signed'] = None; key('order_never_signed', [orders[-1]['order_id']], D.fromisoformat(orders[-1]['sent']) + TD(31))
    if 'order_vs_note' in pl: key('order_vs_note', [docs['order']['doc_id'], docs['dc']['doc_id']], ref)
    if 'visit_note_wrong_problem' in pl: key('visit_note_wrong_problem', [docs['f2f']['doc_id'], docs['order']['doc_id']], ref)
    if outw: key('visit_note_out_of_window', [docs['f2f']['doc_id']], ref)
    if 'medicine_lists_disagree' in pl: key('medicine_lists_disagree', [docs['hm']['doc_id'], docs['om']['doc_id']], ref)
    if ruth:
        doc('Hospital doctor note', D(2026, 5, 1), 'Main reason for this visit: hip fracture repair. Ruth Ellingsworth was seen in person on the ward. She needs nursing for the incision and a new blood thinner, and physical therapy to walk safely.', dr['name'], known=at(soc, 9, 40)); doc('Answer from the office', soc, 'Please add nursing 2 times a week for 2 weeks, then once a week, and an aide 2 times a week.', follow['name'], known=at(soc, 8, 5))
        key('order_vs_note', [docs['order']['doc_id'], docs['dc']['doc_id']], ref, iso(soc)); key('visit_note_wrong_problem', [docs['f2f']['doc_id']], ref, iso(soc)); key('medicine_lists_disagree', [docs['hm']['doc_id'], docs['om']['doc_id']], ref, iso(soc)); key('scores_contradict', ids([x for x in plan if x['disc'] == 'AIDE' and x['v']['day'] <= 21]), day(21), iso(day(21)), "The aide has helped by hand on six visits in a row. The nurse's first entry on day 21 says safe with no help.")
    # ------------------------------------------------ closing papers and the 31 days after
    dcs = [x for x in plan if x['typ'] == 'DC']
    if dcs:
        x = dcs[-1]; dd = x['date']; late = 'discharge_summary_late' in pl; sd = add_bus(dd, R.randint(9, 14) if late else 3 if ruth else R.randint(1, 4)); fe, fs = [r for r in ASSESS if r['reason'] == 9][-1]['function_total'], ASSESS[0]['function_total']; truth.update(function_at_start=fs, function_at_discharge=fe)
        if p['payer'] != 'PAY-6': doc('Notice that care is ending', dd - TD(3 if ruth else R.randint(2, 5)), f"Covered home health for {who} is planned to end on {iso(dd)}. How to ask for a review is on this page. Signed by the patient.", 'Agency')
        s = doc('Discharge summary', sd, f"{who}, home health {iso(soc)} to {iso(dd)} for {label}. Function total {fe} of 60 at discharge, {fs} at the start. Medicines and instructions left in the home. Sent to {follow['name']}.", x['v']['staff_id'], discharged=iso(dd)); doc('Patient instructions', dd, f"What to watch for, who to call and the next visit with {follow['name']}. Approved by a clinician.", x['v']['staff_id'])
        if late: key('discharge_summary_late', [s['doc_id']], add_bus(dd, 6))
        back = not ruth and R.random() < (.09 if t['traj'] == 'improve' else .16); W.add('operations/after-discharge.jsonl', dict(patient_id=pid, discharged=iso(dd), watch_ends=iso(dd + TD(31)), follow_up_call=iso(add_bus(dd, 2)) if R.random() < .8 or ruth else None, unplanned_hospital_stay=iso(dd + TD(R.randint(3, 29))) if back else None, home_at_31_days=not back)); pat['status'] = 'Discharged'
    else: pat['status'] = {'death': 'Died at home', 'transfer_dc': 'Discharged to a hospital'}[ev]
    # ------------------------------------------------ money
    vis = [x for x in plan if x['status'] == 'done' and x['typ'] != 'AIDE_SUP']
    if p['payer'] == 'PAY-1':
        nd = soc + TD(R.randint(8, 14) if 'notice_late' in pl else R.randint(1, 4)); W.add('operations/admission-notices.jsonl', dict(notice_id=f"NOA-{pid}-1", patient_id=pid, start_of_care=iso(soc), sent=iso(nd), reply='Accepted'))
        if 'notice_late' in pl: key('notice_late', [f"NOA-{pid}-1"], soc + TD(6))
        if second: W.add('operations/admission-notices.jsonl', dict(notice_id=f"NOA-{pid}-2", patient_id=pid, start_of_care=iso(soc2), sent=iso(soc2 + TD(2)), reply='Accepted'))
    if MA(p):
        block, left_, n_ok, a_no, ask, mine = pay['first_block'], pay['ask_again_when_left'], 0, 0, ref, []
        while n_ok < len(vis):
            a_no += 1; frm = soc if a_no == 1 else vis[n_ok]['date']; mine.append(W.add('operations/authorizations.jsonl', dict(auth_id=f"{pid}-AU{a_no:02d}", patient_id=pid, payer_id=p['payer'], asked=iso(ask), answered=iso(min(ask + TD(pay['decision_days']), frm)), approved_visits=block, first_day=iso(frm), last_day=iso(frm + TD(75)), sent_with=[vis[max(0, n_ok - left_ - 1)]['v']['note_id']] if a_no > 1 else [docs['order']['doc_id']], answer='Approved'))); n_ok += block; ask = vis[min(max(0, n_ok - left_ - 1), len(vis) - 1)]['date']
        if 'visits_past_approval' in pl:
            if len(mine) > 1: g = mine.pop(); W.rows['operations/authorizations.jsonl'].remove(g)
            else: mine[0]['approved_visits'] = len(vis) - 2
            key('visits_past_approval', [m['auth_id'] for m in mine], vis[sum(m['approved_visits'] for m in mine)]['date'])
        W.add('operations/eligibility-checks.jsonl', dict(patient_id=pid, payer_id=p['payer'], checked_at=at(D(lastdate.year, lastdate.month, 1), 7), active=True, other_agency_open=False, hospice=False, why='First of the month'))
    cn = 0
    for e in ((1, 2) if second else (1,)):
        s0 = soc if e == 1 else soc2; left_ = [x for x in vis if x['ep'] == e]
        while left_:
            per, left_ = [x for x in left_ if (x['date'] - s0).days < 30], [x for x in left_ if (x['date'] - s0).days >= 30]
            if per:
                cn += 1; pe = s0 + TD(29) if left_ else max(x['date'] for x in per); mine = [o for o in orders if o['taken'] <= iso(pe)]; hold = [o for o in mine if not o['signed']]; bill = max([pe + TD(4)] + [D.fromisoformat(o['signed']) + TD(1) for o in mine if o['signed']]); un = [x for x in per if x is unsigned]
                amt = int((1450 + 95 * len(per)) * (1.1 if t.get('wound') else 1)) * 100 if p['payer'] == 'PAY-1' else sum(RATE[x['disc']][p['payer']] for x in per)
                cl = W.add('operations/claims.jsonl', dict(claim_id=f"{pid}-C{cn:02d}", patient_id=pid, payer_id=p['payer'], branch=p['branch'], from_=iso(s0), to=iso(pe), visits=dict(collections.Counter(x['disc'] for x in per)), visit_ids=[x['v']['visit_id'] for x in per], charge_cents=int(amt * 1.3), expected_cents=amt, status='On hold' if hold else 'Sent', sent=None if hold else iso(bill), hold_reason=f"Unsigned order {hold[0]['order_id']}" if hold else None, paid_cents=None))
                if un: key('unsigned_note_on_claim', [cl['claim_id'], un[0]['v']['note_id']], pe + TD(4))
                if not hold:
                    W.add('operations/claim-replies.jsonl', dict(claim_id=cl['claim_id'], at=iso(bill + TD(1)), reply='Accepted for processing')); paid_on = add_bus(bill, R.randint(10, 18)); faulty = pl & {'visit_note_wrong_problem', 'visit_note_out_of_window', 'visits_past_approval'}
                    if (faulty and R.random() < .4) or (clean and R.random() < .045):
                        W.add('operations/denials.jsonl', dict(claim_id=cl['claim_id'], patient_id=pid, payer_id=p['payer'], denied=iso(paid_on), reason=('Visits above the approved number' if faulty == {'visits_past_approval'} else 'No timely face-to-face visit in the record') if faulty else 'Records not received', appeal_due=iso(paid_on + TD(pay['appeal_days'])), appealed=None if faulty else iso(paid_on + TD(R.randint(6, 20))), outcome='Open' if faulty else 'Paid on appeal')); cl['status'] = 'Denied' if faulty else 'Paid on appeal'
                        if clean: W.add('operations/faxes.jsonl', dict(fax_id=f"FAX-{cl['claim_id']}", direction='Out', from_office='', patient_id=pid, pages=R.randint(12, 60), at=at(bill + TD(3), 10, 2), route='Fax', result='Delivered', documents=[])); look('denied_in_error', 'The payer said records never came. The fax receipt shows they did, and the appeal was paid', [cl['claim_id'], f"FAX-{cl['claim_id']}"]); paid_on = add_bus(paid_on, 30)
                    if cl['status'] != 'Denied': cents = amt if R.random() > .012 else int(amt * .92); W.add('operations/remittances.jsonl', dict(claim_id=cl['claim_id'], patient_id=pid, payer_id=p['payer'], branch=p['branch'], paid=iso(paid_on), expected_cents=amt, paid_cents=cents, note='' if cents == amt else 'Paid under the contract')); cl['paid_cents'] = cents; cl['status'] = 'Paid' if cl['status'] == 'Sent' else cl['status']
            s0 += TD(30)
    p.update(soc=soc, end=lastdate, freq=freq)
    # ------------------------------------------------ messages, supplies, medicines, home readings, labs
    long = max(2, (lastdate - soc).days)
    for k in range(R.randint(1, 4)):
        way, wayin, text, ans = R.choice([('Out', 'Text', 'Your visit is tomorrow between 9 and 11. Reply YES if that works.', 'YES'), ('In', 'Text', 'Can Thursday be moved to the afternoon?', 'A scheduler confirmed 2 pm.'), ('In', 'Phone', 'The daughter called. Almost out of supplies.', 'The supply clerk took it.'), ('In', 'Voicemail', 'The new pill makes the patient dizzy.', 'A nurse called back the same hour.'), ('Out', 'Phone', 'Asked how the patient is doing.', 'Doing well.')])
        if wayin != 'Text' or pat['texting'] == 'Yes': W.add('operations/patient-messages.jsonl', dict(message_id=f"MSG-{pid}-{k}", patient_id=pid, at=at(soc + TD(R.randint(1, long)), R.randint(8, 20), R.randrange(60)), direction=way, way=wayin, text=text, answer=ans, delivered=R.random() > .02))
    for m in (hosp_meds if hos else office_meds): W.add('operations/medicines.jsonl', dict(patient_id=pid, medicine=m, on_hospital_list=True if hos else None, on_office_list=m in office_meds, in_the_home=True, last_filled=iso(ref - TD(R.randint(0, 25)))))
    SUP = dict(wound_care='Dressings, 2 weeks', ostomy='Pouches, 2 weeks', catheter='Catheter kits, 2', oxygen='Home oxygen set-up', tube_airway='Suction and tube supplies', injection_iv='IV or injection supplies')
    for n in t['needs']:
        if n in SUP: W.add('operations/supplies.jsonl', dict(patient_id=pid, ordered=iso(soc), item=SUP[n], supplier='Marlow Home Supply (made up)', needed_by=iso(soc + TD(2)), arrived=iso(soc + TD(R.choice([1, 1, 2, 2, 4]))), cost_cents=R.randint(1800, 14500)))
    if p['tpl'] == 'heart_failure':
        for k in range(min(28, long)):
            if R.random() < .85: W.add('operations/home-readings.jsonl', dict(patient_id=pid, date=iso(soc + TD(k)), kind='Weight', value=wt + R.choice([-1, 0, 0, 1]) + k // 14, unit='pounds'))
    if p['tpl'] in ('risky_pills', 'complex_plan', 'surgical_infection', 'b12') and R.random() < .8: d_ = soc + TD(R.randint(5, 20)); W.add('operations/lab-and-imaging.jsonl', dict(patient_id=pid, date=iso(d_), test=R.choice(['Kidney function', 'Blood count', 'Potassium']), result=R.choice(['In range', 'In range', 'Slightly low']), ordered_by=follow['practitioner_id'], in_chart_at=at(d_ + TD(1), 9)))
