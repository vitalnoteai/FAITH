"""Checks the made-up agency. It finds mistakes from the records alone, then compares with the answer key.
usage: python3 -I verify.py FOLDER      Shares no code with the generator."""
import sys, os, json, csv, re, glob, datetime as dt
from collections import Counter, defaultdict
F = sys.argv[1]; D = dt.date.fromisoformat; bad = []
def J(p): return [json.loads(l) for l in open(os.path.join(F, p), encoding='utf-8')]
def C(p): return list(csv.DictReader(open(os.path.join(F, p), encoding='utf-8', newline='')))
def P(k): return [r for b in ('north', 'south', 'east', 'west') for r in J(f'patients/{b}-{k}.jsonl')]
def need(ok, what, more=''):
    if not ok: bad.append((what, more))
pats = {r['patient_id']: r for r in P('patients')}; V = P('visits'); docs = P('documents'); A = P('assessments'); O = P('orders'); E = P('visit-entries')
op = lambda n: J(f'operations/{n}.jsonl')
ref = {r['patient_id']: r for r in op('referrals')}; stays = defaultdict(list); auth = defaultdict(list); claims = op('claims'); prom = op('promises'); cap = op('open-capacity'); noa = op('admission-notices')
for r in op('hospital-stays'): stays[r['patient_id']].append(r)
for r in op('authorizations'): auth[r['patient_id']].append(r)
G = lambda rows: (lambda d: [d[r['patient_id']].append(r) for r in rows] and d or d)(defaultdict(list))
vp, dp, ap, orp = G(V), G(docs), G(A), G(O); staff = {r['staff_id']: r for r in C('agency/staff.csv')}; doc = {r['doc_id']: r for r in docs}
gap = lambda a, b: (D(b[:10]) - D(a[:10])).days
def busdays(a, b):
    n, d = 0, D(a)
    while d < D(b): d += dt.timedelta(1); n += d.weekday() < 5
    return n
found = defaultdict(set); hit = lambda pid, k: found[pid].add(k)
CHECK = {'EVAL', 'REASSESS', 'SOC', 'ROC', 'RECERT', 'FOLLOWUP', 'DC', 'DISC_DC'}
for pid, r in ref.items():
    vs = sorted(vp[pid], key=lambda v: (v['date'], v['visit_id'])); ds = {}; [ds.setdefault(d['kind'], []).append(d) for d in dp[pid]]
    if r['decision'].startswith('Declined'): need(not vs, 'a declined patient has visits', pid); continue
    soc = vs[0]['date']; start = max(r['received_at'][:10], r['home_on'] or r['received_at'][:10]); done = [v for v in vs if v['status'] == 'done']; text = lambda v: doc[v['note_id']]['text'] if v['note_id'] else ''
    if not r['ordered_start'] and gap(start, soc) > 2: hit(pid, 'first_visit_late')
    if r['ordered_start']: need(soc == r['ordered_start'], 'an ordered start was not kept', pid)
    if r['decision'].endswith('not admitted'): need([v['visit_type'] for v in vs] == ['NOT_ADMITTED'], 'not admitted, with other visits', pid)
    order = ds['Home health referral order'][0]['text']; dc = ds.get('Hospital discharge summary', [{'text': ''}])[0]['text']; f2 = ds['Visit note from the ordering office'][0]
    if 'drainage' in dc or 'draining' in dc:
        if 'nursing' not in order.lower(): hit(pid, 'order_vs_note')
    more = ds.get('Hospital doctor note', [])
    if f2['text'].startswith('Main reason for this visit: ') and r['reason'].lower() not in f2['text'].lower(): hit(pid, 'visit_note_wrong_problem')
    elif not -90 <= gap(soc, f2['dated']) <= 30: hit(pid, 'visit_note_out_of_window')
    if 'Hospital medicine list' in ds:
        a, b = [set(ds[k][0]['text'].split(': ', 1)[1].rstrip('.').split('; ')) for k in ('Hospital medicine list', 'Office medicine list')]
        if a != b and not any('office list does not' in text(v) for v in done): hit(pid, 'medicine_lists_disagree')
    said = ' '.join(d['text'] for k in ('Hospital discharge summary', 'Visit note from the ordering office', 'Office problem list') for d in ds.get(k, []))
    if any(x['words'] not in said for o in orp[pid] for x in o['diagnoses'] or []): hit(pid, 'diagnosis_not_in_doctors_record')
    for s in stays[pid]:
        if s['kind'] != 'Inpatient': continue
        t = [a for a in ap[pid] if a['reason'] in (6, 7)]; need(len(t) == 1, 'an inpatient stay without one transfer record', pid)
        if gap(s['agency_learned'], t[0]['completed']) > 2: hit(pid, 'transfer_recorded_late')
        if s['to']:
            b = [a for a in ap[pid] if a['reason'] in (1, 3) and a['started'] >= s['to']]; need(b, 'home from the hospital and never seen', pid)
            if b and gap(s['to'], b[0]['started']) > 2: hit(pid, 'late_resumption')
            need(not any(s['from'] <= v['date'] < s['to'] for v in vs), 'a visit during a hospital stay', pid)
    if any(v['status'] == 'scheduled' for v in vs): hit(pid, 'ordered_visit_not_made')
    if any(o['signed'] is None or gap(o['sent'], o['signed']) > 30 for o in orp[pid]): hit(pid, 'order_never_signed')
    for n in (n for n in noa if n['patient_id'] == pid):
        if gap(n['start_of_care'], n['sent']) > 5: hit(pid, 'notice_late')
    for a in ap[pid]:
        if a['reason'] == 4 and not 56 <= gap(soc, a['started']) + 1 <= 60: hit(pid, 'recertification_outside_window')
        if a['reason'] == 3 and a['serves_as_recertification'] and not 56 <= gap(soc, a['started']) + 1 <= 60: hit(pid, 'recertification_outside_window')
        if a['reason'] in (1, 3, 4, 5, 9) and a['role'] not in ('RN', 'PT', 'OT', 'ST'): hit(pid, 'wrong_person_did_assessment')
        if a['reason'] == 1 and gap(a['started'], a['completed']) > 5: bad.append(('a start assessment took more than 5 days', pid))
        if a['function_scores']:
            need(sum(a['function_scores'].values()) == a['function_total'] and all(1 <= x <= 6 for x in a['function_scores'].values()), 'function scores do not add up', pid)
            if a['function_scores']['toileting_hygiene'] >= 5 and any(v['role'] == 'AIDE' and 0 < gap(v['date'], a['started']) <= 7 and 'Helped by hand with the toilet' in text(v) for v in done): hit(pid, 'scores_contradict')
    first2 = [v for v in vs if v['episode'] == 1]
    if first2 and max((gap(soc, v['date']) for v in first2 if v['discipline'] in ('SN', 'PT', 'ST', 'OT')), default=0) >= 60 and vs[0]['visit_type'] == 'SOC': need(any(a['reason'] == 4 or a.get('serves_as_recertification') for a in ap[pid]), 'care went past day 60 with no recertification', pid)
    for th in ('PT', 'OT', 'ST') if vs[0]['visit_type'] != 'NOT_ADMITTED' else ():
        prev = None
        for v in (v for v in done if v['discipline'] == th):
            if v['visit_type'] in CHECK or (v['episode'] == 2 and prev is None): prev = v['date']
            elif prev is None: bad.append(('therapy started with no evaluation', pid))
            elif gap(prev, v['date']) > 30: hit(pid, 'therapy_check_late')
    sups = [v['date'] for v in done if v['visit_type'] == 'AIDE_SUP' or 'AIDE_SUP' in v['also']]; back = [s['to'] for s in stays[pid] if s['kind'] == 'Inpatient' and s['to']]
    for e in (1, 2):
        aides = [v['date'] for v in vs if v['role'] == 'AIDE' and v['episode'] == e]
        for d in aides:
            seg = [a for a in aides if not back or (a > back[0]) == (d > back[0]) or e == 2]; last = max([s for s in sups if s <= d and s >= seg[0]] + [seg[0]])
            if gap(last, d) > 14: hit(pid, 'aide_supervision_late')
    if any(' drives h' in text(v) and 'job' in text(v) for v in done): hit(pid, 'homebound_contradicted')
    sn = [v for v in done if v['discipline'] == 'SN' and v['visit_type'] != 'AIDE_SUP']; vit = [re.search(r'Blood pressure [^\n]*', text(v)) for v in sn]; vit = [m and m.group(0) for m in vit]
    if any(vit[i] and vit[i] == vit[i+1] == vit[i+2] for i in range(len(vit) - 2)): hit(pid, 'note_copied_forward')
    ended = [i for i, v in enumerate(sn) if 'nothing left to teach' in text(v)]
    if ended and len(sn) - ended[0] - 1 >= 3 and all('Checked vital signs.' in text(v) for v in sn[ended[0]+1:]): hit(pid, 'need_ended_visits_went_on')
    t = [text(v) for v in done]
    if any('Goal of walking 150 feet: met' in x for x in t) and any('Goal of walking 150 feet: not met' in x for x in t): hit(pid, 'goal_said_met_and_not_met')
    for s in ds.get('Discharge summary', []):
        if busdays(s['discharged'], s['dated']) > 5: hit(pid, 'discharge_summary_late')
    bill = [v for v in done if v['visit_type'] != 'AIDE_SUP']
    if auth[pid]:
        if len(bill) > sum(a['approved_visits'] for a in auth[pid]): hit(pid, 'visits_past_approval')
VD = {v['visit_id']: v for v in V}
for c in claims:
    for i in c['visit_ids']:
        need(VD[i]['status'] == 'done' and c['from'] <= VD[i]['date'] <= c['to'], 'a claim lists a visit that was not made in its dates', c['claim_id'])
        if doc[VD[i]['note_id']]['signed_at'] is None: hit(c['patient_id'], 'unsigned_note_on_claim')
    if c['sent']: need(all(o['signed'] and o['signed'] <= c['sent'] for o in orp[c['patient_id']] if o['taken'] <= c['to']), 'a claim went out before its orders were signed', c['claim_id'])
CP = {(r['branch'], r['discipline'], r['week_of']): r['openings_for_new_patients'] for r in cap}
for p in prom:
    w = D(p['promised_start']); w -= dt.timedelta(w.weekday()); b = ref[p['patient_id']]['branch']; n = min(CP[(b, d, w.isoformat())] for d in p['disciplines'])
    if n == 0: hit(p['patient_id'], 'promise_without_staff')
# ---- against the answer key
key = J('answer-key/planted-mistakes.jsonl'); K = defaultdict(set); [K[k['patient_id']].add(k['kind']) for k in key]; RUTH = 'MU-0001'
open_ = {p: {k['kind'] for k in key if k['patient_id'] == p and not k['settled_on']} for p in K}
for pid in pats:
    if pid == RUTH: continue
    a, b = found[pid], open_.get(pid, set())
    need(not a - b, 'found in the records and not in the key', (pid, sorted(a - b))); need(not b - a, 'in the key and not findable in the records', (pid, sorted(b - a)))
ids = {x for r in docs for x in [r['doc_id']]} | {v['visit_id'] for v in V} | {a['assessment_id'] for a in A} | {o['order_id'] for o in O} | {c['claim_id'] for c in claims} | {r['referral_id'] for r in ref.values()} | {p['promise_id'] for p in prom} | {s['stay_id'] for x in stays.values() for s in x} | {a['auth_id'] for x in auth.values() for a in x} | {n['notice_id'] for n in noa} | {f['fax_id'] for f in op('faxes')}
look = J('answer-key/looks-wrong-but-is-fine.jsonl')
for k in key + look: need(k['evidence'] and all(e in ids for e in k['evidence']), 'evidence that points at nothing', k['patient_id'])
need(not {l['patient_id'] for l in look} & set(K), 'a patient with a mistake is listed as clean', '')
truth = {t['patient_id']: t for t in J('answer-key/patient-truth.jsonl')}; kinds = Counter(k['kind'] for k in key); N = Counter(n for t in truth.values() if t['answer'] != 'Never admitted' for n in t['skilled_needs'])
types = Counter(v['visit_type'] for v in V if v['status'] == 'done') + Counter(x for v in V for x in v['also']) + Counter({'MISSED': sum(v['status'] == 'missed' for v in V)}); why = Counter(a['reason'] for a in A); ret = Counter()
for p, s in stays.items():
    for x in s:
        if x['kind'] == 'Inpatient' and x['to']: ret[gap(min(v['date'] for v in vp[p]), x['to']) + 1] += 1
need(len(pats) == 1000 and len(K) == 400, 'not 1,000 patients with 400 carrying a mistake', (len(pats), len(K)))
need(all(1 <= len(v) <= 4 if p == RUTH else 1 <= len(v) <= 3 for p, v in K.items()), 'a patient with more than three mistakes', '')
for k, n in kinds.items(): need(n >= 30, 'fewer than 30 of a kind of mistake', (k, n))
need(len(N) == 18 and min(N.values()) >= 30, 'fewer than 30 of a skilled need', sorted(N.items(), key=lambda x: x[1])[:3])
need(set(why) == {1, 3, 4, 5, 6, 7, 8, 9} and min(why.values()) >= 30, 'fewer than 30 of an assessment point', dict(why))
WANT = {'SOC', 'ROC', 'RECERT', 'FOLLOWUP', 'DC', 'EVAL', 'NURSE', 'THERAPY', 'ASSIST', 'REASSESS', 'AIDE', 'AIDE_SUP', 'OVERSIGHT', 'PRN', 'MSW', 'DISC_DC', 'NOT_ADMITTED', 'MISSED'}
need(set(types) == WANT and min(types.values()) >= 30, 'fewer than 30 of a visit type', (WANT ^ set(types), min(types.items(), key=lambda x: x[1])))
need(all(ret[d] >= 5 for d in range(55, 62)), 'returns on days 55 to 61 are thin', {d: ret[d] for d in range(55, 62)}); need(sum(s['kind'] == 'Observation' for x in stays.values() for s in x) >= 30, 'too few observation stays', '')
# ---- ADAPT: every line the clinician gave is sorted once, and nothing appears that wasn't given
EX = {r['visit_id']: r for r in J('answer-key/adapt-expected.jsonl')}; asks = spoken = messy = 0
for r in E:
    x = EX[r['visit_id']]; given = {}
    for e in r['entries']:
        mine = {k: s for k, s in x['lines'].items() if k.split('.')[0] == str(e['n'])}; given.update(mine)
        if e['how'] == 'tap': need(list(mine.values()) == [e['text']], 'a tapped line differs from the key', r['visit_id'])
        else: spoken += 1; need(all(z in e['text'] for s in mine.values() for z in re.findall(r'\d[\d.,/-]*\d|\d', s)), 'a number was lost in the spoken words', r['visit_id']); messy += e['text'].rstrip('.') != '. '.join(s.rstrip('.') for s in mine.values())
    used = [i for v in x['sections'].values() for i in v]; need(sorted(used) == sorted(given) == sorted(x['where_each_line_came_from']), 'ADAPT key does not sort every line once', r['visit_id'])
    note = doc[VD[r['visit_id']]['note_id']]['text']; need(all(s.rstrip('.') in note for s in given.values()), 'a line the clinician gave is missing from the note', r['visit_id']); lines = '\n'.join(l.split(': ', 1)[1] for l in note.split('\n'))
    need(len(re.sub(r'[\s.]', '', lines)) == sum(len(re.sub(r'[\s.]', '', s)) for s in given.values()), 'the note holds words nobody gave', r['visit_id'])
    need(set(x['required_sections']) <= set(x['sections']), 'a finished note is missing a required section', r['visit_id']); lateids = {str(e['n']) for e in r['entries'] if e.get('after_adapt_asked')}; asks += len(x['should_ask'])
    need({s for s, v in x['sections'].items() if set(v) & lateids} == {q['section'] for q in x['should_ask']}, 'a question and its answer do not match', r['visit_id'])
need(set(EX) == {r['visit_id'] for r in E} == {v['visit_id'] for v in V if v['status'] == 'done'}, 'ADAPT key and visits differ', '')
# ---- money ties to the penny
dep = Counter(); [dep.update({(r['paid'], r['payer_id']): r['paid_cents']}) for r in op('remittances')]; need(dep == Counter({(r['date'], r['payer_id']): r['amount_cents'] for r in op('bank-deposits')}), 'payments and deposits differ', '')
led = {(r['month'], r['account']): r['amount_cents'] for r in op('ledger')}; need(sum(v for (m, a), v in led.items() if a == 'Cash received') == sum(dep.values()) and sum(v for (m, a), v in led.items() if a == 'Revenue earned') == sum(c['expected_cents'] for c in claims), 'the ledger does not tie', '')
need(-sum(v for (m, a), v in led.items() if a == 'Field pay and mileage') == sum(r['pay_cents'] + r['mileage_cents'] for r in op('payroll-weeks')), 'payroll does not tie', '')
# ---- people: nobody in two places, nobody outside a license
day = defaultdict(list); [day[(v['staff_id'], v['date'])].append((v['start'], v['end'])) for v in V if v['status'] == 'done']; clash = 0
for k, x in day.items(): x.sort(); clash += sum(a[1] > b[0] for a, b in zip(x, x[1:]))
need(clash == 0, 'a clinician is in two homes at once', clash); need(all(staff[v['staff_id']]['role'] == v['role'] for v in V), 'a visit by someone in another role', '')
# ---- Ruth, against the walk-through
rv = {v['day']: v for v in vp[RUTH]}; ra = {a['reason']: a for a in ap[RUTH]}
need(pats[RUTH]['first'] == 'Ruth' and pats[RUTH]['age'] == 78 and ra[1]['function_total'] == 34 and ra[9]['function_total'] == 49 and ra[1]['expected_function_at_discharge'] == 45.2 and rv[48]['visit_type'] == 'DC' and staff[rv[1]['staff_id']]['first'] == 'Dana' and D(rv[1]['date']).weekday() == 1, 'Ruth does not match the walk-through', '')
need([a['watch_ends'] for a in op('after-discharge') if a['patient_id'] == RUTH] == [(D(rv[1]['date']) + dt.timedelta(78)).isoformat()], "Ruth's page does not stay open to day 79", '')
# ---- everything says it is made up, and nothing looks like a real identifier
n = 0; size = 0
for f in sorted(glob.glob(os.path.join(F, '**/*.*'), recursive=True)):
    if '/agency/' in f or '/patients/' in f or '/operations/' in f:
        size += os.path.getsize(f); rows = [json.loads(l) for l in open(f, encoding='utf-8')] if f.endswith('.jsonl') else C(os.path.relpath(f, F)); n += len(rows)
        need(all(str(r.get('made_up')) == 'True' for r in rows), 'a record is not marked as made up', os.path.basename(f))
        t = open(f, encoding='utf-8').read(); need('\u2014' not in t and '\u2013' not in t, 'a long dash', os.path.basename(f)); need(not re.search(r'\b\d{3}-\d{2}-\d{4}\b', t), 'something shaped like a government number', os.path.basename(f))
live = Counter()
for p, v in [x for x in vp.items() if x[1]]:
    a, b = D(v[0]['date']), D(max(x['date'] for x in v)); d = a
    while d <= b and ref[p]['decision'] == 'Accepted': live[(d.isoformat(), ref[p]['branch'])] += 1; d += dt.timedelta(1)
peak = max({d for d, _ in live}, key=lambda d: sum(live[(d, b)] for b in ('North', 'South', 'East', 'West'))); perwk = Counter((v['staff_id'], D(v['date']).isocalendar()[1]) for v in V if v['status'] == 'done')
nots = sum(e['function_scores'] is None for e in A)
print(f"{n:,} records, {size/1e6:.0f} MB | {len(pats)} patients | {sum(v['status']=='done' for v in V):,} visits made, {types['MISSED']} missed | {len(docs):,} documents, {len(docs)/1000:.0f} a patient | {len(claims):,} claims")
print('busiest day', peak, 'on service', {b: live[(peak, b)] for b in ('North', 'South', 'East', 'West')}, 'total', sum(live[(peak, b)] for b in ('North', 'South', 'East', 'West')))
print('declined', sum(r['decision'] == 'Declined' for r in ref.values()), '| patients with a mistake', len(K), '| mistakes', len(key), '| clean that look wrong', len({l['patient_id'] for l in look}), '| questions ADAPT should ask', asks, '| spoken entries', spoken, 'of which messy', messy, '| numbers corrected out loud', sum(len(x['clinician_corrected_a_number_in']) for x in EX.values()))
print('not expected to improve', sum(t['expected_course'] != 'improve' for t in truth.values()), '| field staff', sum(r['kind'] == 'Field' for r in staff.values()), 'of', len(staff), '| busiest week for one person', max(perwk.values()), 'visits')
need(all(a['instrument'] == ('OASIS-E2' if a['completed'] >= '2026-04-01' else 'OASIS-E1') for a in A), 'an assessment on the wrong version of the form', '')
print('visit types', dict(types)); print('assessment points', dict(sorted(why.items()))); print('skilled needs', dict(N)); print('mistakes', dict(kinds)); print('look-alikes', dict(Counter(l['looks_like'] for l in look)))
if bad:
    print('PROBLEMS', len(bad)); c = Counter(b[0] for b in bad)
    for k, m in c.most_common(): print(m, k, [b[1] for b in bad if b[0] == k][:5])
else: print('The made-up agency checks out: every planted mistake can be found from the records, and nothing is found in a clean patient')
