"""Builds one agency's database. The 35 shared records come straight from registers/DATA-CONTRACTS.csv."""
import csv, os, re
from collections import OrderedDict

ROOT = os.environ.get("FAITH_MASTER", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

def contracts():
    out = OrderedDict()
    with open(os.path.join(ROOT, "registers", "DATA-CONTRACTS.csv"), encoding="utf-8") as h:
        for r in csv.DictReader(h):
            out.setdefault(r["record"], []).append(r)
    return out

def table(record):
    return "rec_" + re.sub(r"[^a-z0-9]+", "_", record.lower()).strip("_")

def kind(form):
    return {"Date and time": "timestamp", "Date": "date"}.get(form, "jsonb" if re.match(r"List|Links", form) else "text")

def shared_records():
    """Each shared record is a view with one column for each field. What a person adds and what the engine works out both show in it."""
    sql = []
    for rec, fields in contracts().items():
        t, src = table(rec), re.sub(r"[^a-z0-9]+", "-", rec.lower()).strip("-")
        def col(f):
            n, k = f["field"], kind(f["form_or_allowed_values"])
            return f"body->'{n}' as \"{n}\"" if k == "jsonb" else f"nullif(body->>'{n}', '')::{k} as \"{n}\"" if k != "text" else f"body->>'{n}' as \"{n}\""
        cols = ", ".join(["row_id", "known_at"] + [col(f) for f in fields])
        sql.append(f"""create view {t} with (security_invoker = true) as select {cols} from (
            select max(part_id) row_id, max(known_at) known_at, merged(body order by known_at, part_id) body from part where source = '{src}' group by record_key
            union all select null, at_clock, body from worked_out where source = '{src}') x;""")
        for f in fields:
            note = f"{f['field_id']}. {f['what_it_holds']}. Needed: {f['when_its_required']}".replace("'", "''")
            sql.append(f"comment on column {t}.\"{f['field']}\" is '{note}';")
    return "\n".join(sql)

BASE = r"""
create table person (person_id text primary key, name text not null, role text not null, branch text, kind text not null check (kind in ('person','family','office','part of FAITH')), office text,   -- the doctor's office or hospital somebody signs in from
  login text unique, password_hash text, active boolean not null default true);
create table session (token_hash text primary key, person_id text not null references person, acts_as text references person, csrf text not null, last_patient text, locked boolean not null default false, device text, last_used timestamptz not null default now(), started timestamptz not null default now(), ends timestamptz not null,
  verified_at timestamptz not null default now(), left_at text);   -- when they last gave their password, and the page they were on when they locked it
create table agency_clock (only_one boolean primary key default true check (only_one), now_at timestamp not null, chart_stopped timestamp);          -- when the chart last answered, while it isn't answering
create table batch (batch_id bigint generated always as identity primary key, name text not null, added_by text not null references person, typed_by text references person, added_at timestamptz not null default now(), records int not null default 0, parts int not null default 0);
create table part (part_id bigint generated always as identity primary key, source text not null, record_key text not null, patient_id text, branch text, known_at timestamp not null, body jsonb not null, batch_id bigint not null references batch,
  day text collate "C" generated always as (left(body->>'date', 10)) stored);   -- a real column, because row-level security won't use an index on what's inside the body
create index on part (source, record_key); create index on part (patient_id, source); create index on part (known_at); create index on part (source, day);
-- The patient's and the family's own door. A staff sign-in is never in these tables, and theirs is never in session
create table family_session (token_hash text primary key, person_id text not null references person, csrf text not null, how text not null, started timestamptz not null default now(), last_used timestamptz not null default now(), ends timestamptz not null);
create table passkey (credential_id text primary key, person_id text not null references person, x text not null, y text not null, uses bigint not null, name text, made timestamptz not null default now(), last_used timestamptz, ended timestamptz);
create table family_try (id text primary key, kind text not null check (kind in ('code','passkey','new passkey','invite')), person_id text references person, secret text, tries int not null default 0, used boolean not null default false, made timestamptz not null default now(), ends timestamptz not null);
create table family_rule (role text not null, source text not null, field text not null, primary key (role, source, field));          -- the only fields a patient or a helper may be handed, from access.FAMILY
create table care_team (staff_id text not null, patient_id text not null, from_at timestamp not null, primary key (staff_id, patient_id));
create table write_rule (role text not null, source text not null, scope text not null check (scope in ('all','branch','mine')), primary key (role, source));
create table access_rule (role text not null, source text not null, scope text not null check (scope in ('all','branch','mine')), primary key (role, source));
create table library (library_id bigint generated always as identity primary key, kind text not null check (kind in ('limit','visit type','skilled need','chart section','payer rule')), item_id text not null, version int not null default 1, name text not null, says text not null,
  data jsonb not null default '{}', starts_on date, ends_on date check (ends_on is null or starts_on is null or ends_on >= starts_on), source text not null, where_in_source text, exact_words text, read_on date, read_by text, approved_by text, added_by text, added_at timestamptz not null default now(), why text, unique (kind, item_id, version));
create table preference (person_id text primary key references person, body jsonb not null, changed_at timestamptz not null default now());
create table log (log_id bigint generated always as identity primary key, at timestamptz not null default now(), clock_at timestamp, person_id text not null, acts_as text, did text not null check (did in ('read','changed','refused','signed in','signed out','AI call')), what text not null, patient_id text, detail jsonb);
create index on log (at);
create table ai_limit (only_one boolean primary key default true check (only_one), tell_at numeric not null, stop_at numeric not null);
create table ai_use (use_id bigint generated always as identity primary key, at timestamptz not null default now(), month text not null, what_for text not null, model text not null, cost numeric not null check (cost >= 0), result text not null);
create table notice (notice_id bigint generated always as identity primary key, at timestamptz not null default now(), to_whom text not null, words text not null, once_key text unique);

create function no_rewrite() returns trigger language plpgsql as $$ begin raise exception 'This record only grows. Nothing in it is changed or removed'; end $$;
create trigger keep_log before update or delete on log for each row execute function no_rewrite();
create trigger keep_library before delete on library for each row execute function no_rewrite();
create function only_ends_sooner() returns trigger language plpgsql as $$ begin
  if to_jsonb(new) - 'ends_on' <> to_jsonb(old) - 'ends_on' or new.ends_on is null or new.ends_on > coalesce(old.ends_on, 'infinity') then raise exception 'A version of a rule never changes. Add a new one instead'; end if;
  return new; end $$;
create trigger keep_versions before update on library for each row execute function only_ends_sooner();
create trigger keep_part before update on part for each row execute function no_rewrite();

-- The made-up year already knows how each visit turned out. Once somebody really makes a visit here, their visit is the one that happened, so the year's own ending for it is set aside. Nothing is deleted.
create table set_aside (part_id bigint primary key references part, visit text not null, at timestamp not null, person_id text not null);
-- What a device sent, by its own number, with the answer it got. The same thing sent twice gets the first answer again.
create table device_sent (uid text primary key, person_id text not null, device text, kind text not null, visit text, answer jsonb, at timestamptz not null default now());
-- The stand-ins for everyone outside: the chart, and later the fax line, the phone company and the clearinghouse. One key can land there once.
create table practice (only_one boolean primary key default true check (only_one), body jsonb not null default '{}');          -- what's broken today on the made-up phones. The founder sets it, and nothing decides by it
insert into practice default values;
create table outside (service text not null, key text not null, at_clock timestamp not null, body jsonb not null, primary key (service, key));

create aggregate merged(jsonb) (sfunc = jsonb_concat, stype = jsonb, initcond = '{}');
create function me() returns person language sql stable security definer set search_path = public as $$ select p from person p where person_id = current_setting('faith.person', true) and active $$;

alter table part enable row level security;
create policy seen on part for select using (
  known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside)
  -- While the chart isn't answering, nothing it learned since then has come in. What people wrote in FAITH itself is still here.
  and (known_at <= (select coalesce(chart_stopped, 'infinity') from agency_clock) or source <> all('{visits,visit-entries,documents,orders,medicines,assessments,home-readings,hospital-stays,lab-and-imaging,supplies,electronic-visit-verification,chart-activity,patients,infections,incidents}') or batch_id not in (select batch_id from batch where added_by = 'FAITH-LOADER'))
  and exists (select 1 from access_rule a where a.role = (select (me()).role) and a.source = part.source and (a.scope = 'all'
    or (a.scope = 'branch' and part.branch = (select (me()).branch))
    or (a.scope = 'mine' and part.patient_id in (select t.patient_id from care_team t where t.staff_id = (select (me()).person_id) and t.from_at <= (select now_at from agency_clock))))));
-- A message can always be read by the one it was sent to and the one who sent it, whatever their job. Nobody else gains anything from this.
create policy to_me on part for select using (source = 'message' and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside)
  and (select (me()).person_id) in (body->'to'->>'person', body->'about'->>'sent_by'));
-- A possible emergency can be opened by everyone who was called about it, and a job by whoever's job it is, whatever else they may read (HH-568).
create function called_me(k text) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from part where source = 'emergency' and record_key = k and body->'called' @> jsonb_build_array(jsonb_build_object('person', (me()).person_id))) $$;
create policy my_emergency on part for select using (source = 'emergency' and known_at <= (select now_at from agency_clock) and called_me(record_key));
create function my_job(k text) returns boolean language sql stable security definer set search_path = public as $$
  select coalesce((select p.body->'has_it'->>'person' = (me()).person_id or p.body->'has_it'->>'person' is null and p.body->'has_it'->>'seat' = (me()).role and (p.branch = (me()).branch or (me()).branch is null or (me()).branch = 'All')
    from part p where source = 'promise' and record_key = k and body ? 'has_it' and known_at <= (select now_at from agency_clock) order by known_at desc, part_id desc limit 1), false) $$;
create policy my_job on part for select using (source = 'promise' and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside) and my_job(record_key));
create policy does_job on part for insert with check (source = 'promise' and known_at = (select now_at from agency_clock) and my_job(record_key));
-- A complaint that came in as a message is read by whoever handles complaints and by whoever has the job. The person it may be about can't open it on a page, in a list or on a
-- phone, and neither can anyone else on the care (HH-562). This narrows every rule above for these three kinds of record, so no page has to remember to hide it.
create function handles_complaints() returns boolean language sql stable security definer set search_path = public as $$
  select coalesce((me()).kind = 'part of FAITH' or (me()).role = any ('{Founder,Patient care manager,Branch manager,Director of nursing,Administrator,Compliance lead,Privacy officer}'), false) $$;
create function hushed(k text) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from part where source = 'promise' and record_key = k and body->'problem'->>'kind' = 'complaint') or exists (select 1 from part where source = 'conversation' and record_key = k and body->'read_as' @> '[{"kind": "complaint"}]') $$;
create policy quiet on part as restrictive for select using (source not in ('promise', 'conversation', 'communication-event') or (select handles_complaints())
  or not hushed(case when source = 'communication-event' then split_part(record_key, ':', 1) else record_key end) or source = 'promise' and my_job(record_key));
-- A complaint or an incident can be opened by the person who has it. Its owner's job and the compliance lead come from the rules above (HH-687).
create function owns_case(s text, k text) returns boolean language sql stable security definer set search_path = public as $$
  select coalesce((select body->>'owner_person' from part where source = s and record_key = k and body ? 'owner_person' order by known_at desc, part_id desc limit 1) = (me()).person_id, false) $$;
create policy my_case on part for select using (source in ('complaints', 'incidents') and known_at <= (select now_at from agency_clock) and owns_case(source, record_key));
-- An offer of a visit is seen and answered by the person it was made to, before the patient is theirs.
create function offered(k text) returns boolean language sql stable security definer set search_path = public as $$
  select coalesce((select body->>'to' from part where source = 'visit-offer' and record_key = k and body ? 'to' order by part_id limit 1) = (me()).person_id, false) $$;
create policy my_offer on part for select using (source = 'visit-offer' and known_at <= (select now_at from agency_clock) and offered(record_key));
create policy answers_offer on part for insert with check (source = 'visit-offer' and known_at = (select now_at from agency_clock) and offered(record_key) and not body ? 'to');
create policy added on part for insert with check (known_at = (select now_at from agency_clock)
  and exists (select 1 from write_rule a where a.role = (select (me()).role) and a.source = part.source and (a.scope = 'all'
    or (a.scope = 'branch' and part.branch = (select (me()).branch))
    or (a.scope = 'mine' and part.patient_id in (select t.patient_id from care_team t where t.staff_id = (select (me()).person_id) and t.from_at <= (select now_at from agency_clock))))));

-- A patient or a helper reads no record. They have no access rule, so part, worked_out and every view of them are empty for them. What they get is family(), below:
-- the listed fields of the listed records about their one patient. The same goes for everything else in this database: it's closed to them, even after their access ended.
create function outsider() returns boolean language sql stable security definer set search_path = public as $$ select exists (select 1 from person where person_id = current_setting('faith.person', true) and kind in ('family', 'office')) $$;
-- How many things have been said on one patient's line, held back or not, so two people who see different parts of it never give two calls the same number. It's a count and nothing else.
create function said_so_far(p text) returns bigint language sql stable security definer set search_path = public as $$
  select count(distinct (record_key, body->>'sent_at' is not null)) from part where source = 'conversation' and patient_id = p and not outsider() $$;
create function my_patient() returns text language sql stable security definer set search_path = public as $$
  select t.patient_id from care_team t, agency_clock k, me() m where m.kind = 'family' and t.staff_id = m.person_id and t.from_at <= k.now_at
    and (m.role = 'Patient' or m.role = 'Helper' and exists (select 1 from (select merged(body order by known_at, part_id) b from part where source = 'contact' and record_key = 'contact-' || t.patient_id || '-helper' and known_at <= k.now_at) h
      where h.b->'may_hear_about' ?| '{visits,everything}' and coalesce(h.b->>'state', '') not in ('ended', 'wrong number')))
    and not exists (select 1 from (select merged(body order by known_at, part_id) b from part where source = 'patients' and record_key = t.patient_id and known_at <= k.now_at) p where p.b->>'status' like 'Died%') limit 1 $$;
-- Keeps the listed fields of one record and drops the rest. 'answers.who' reaches inside, and inside each line of a list.
create function only_these(b jsonb, f text[]) returns jsonb language plpgsql immutable set search_path = public as $$ begin
  if jsonb_typeof(b) = 'array' then return (select coalesce(jsonb_agg(only_these(x, f) order by n), '[]') from jsonb_array_elements(b) with ordinality t(x, n)); end if;
  if jsonb_typeof(b) <> 'object' then return null; end if;
  return (select coalesce(jsonb_object_agg(e.k, case when e.k = any(f) then e.v else only_these(e.v, s.sub) end), '{}') from jsonb_each(b) e(k, v), lateral (select array_agg(substr(p, length(e.k) + 2)) sub from unnest(f) p where starts_with(p, e.k || '.')) s where e.k = any(f) or s.sub is not null); end $$;
create function family(p_source text, p_as text default null) returns table(key text, first_known timestamp, last_known timestamp, body jsonb) language plpgsql stable security definer set search_path = public as $$
#variable_conflict use_column
declare pid text := my_patient(); r text := (me()).role; f text[]; t timestamp; stopped timestamp; begin
  if p_as is distinct from r and p_as is not null then if r = 'Patient' and p_as = 'Helper' then r := p_as; else return; end if; end if;          -- a patient may look at what their helper sees, and nobody else may look as anyone
  select array_agg(field) into f from family_rule where role = r and source = p_source; if pid is null or f is null then return; end if;
  select now_at, coalesce(chart_stopped, 'infinity') into t, stopped from agency_clock;
  return query select x.k, x.a, x.z, only_these(x.b, f) from (
      select p.record_key k, min(p.known_at) a, max(p.known_at) z, merged(p.body order by p.known_at, p.part_id) b from part p where p.source = p_source and p.patient_id = pid and p.known_at <= t and p.part_id not in (select part_id from set_aside)
        and (p.known_at <= stopped or p.batch_id not in (select batch_id from batch where added_by = 'FAITH-LOADER')) group by p.record_key
      union all select w.record_key, w.at_clock, w.at_clock, w.body from worked_out w where w.source = p_source and w.patient_id = pid) x
    where case p_source when 'conversation' then x.b->'about'->>'direction' = 'In' or x.b->>'sent_at' is not null          -- a message nobody has sent yet isn't theirs to read
      when 'communication-event' then exists (select 1 from part q where q.source = 'conversation' and q.record_key = x.b->>'thread' and q.patient_id = pid)          -- what staff say to each other never shows
      when 'promise' then x.b->'came_from'->>'entry' is not null and x.k not like 'ITEM-%' when 'follow-line' then x.k not like 'ITEM-%'          -- jobs from their own messages, and not what a nurse opened
      when 'orders' then x.b->>'signed' is not null when 'contact' then r = 'Patient' or x.k = 'contact-' || pid || '-helper' else true end order by x.a, x.k; end $$;
-- Whether this person's job writes this kind of record for this patient. The same three answers as the policy above.
create function writes_for(p_source text, p_patient text) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from write_rule a, me() m where a.role = m.role and a.source = p_source and (a.scope = 'all' or a.scope = 'branch' and m.branch = (select max(branch) from part where source = 'patients' and patient_id = p_patient)
    or a.scope = 'mine' and p_patient in (select patient_id from care_team where staff_id = m.person_id and from_at <= (select now_at from agency_clock)))) $$;
-- The office opens the door. One sign-in for the patient and one for the helper the patient named. A new helper takes the place of the one before.
create function invite_family(p_patient text, p_role text, p_name text) returns text language plpgsql security definer set search_path = public as $$
declare k text := 'FAM-' || p_patient; old text; begin
  if p_role not in ('Patient', 'Helper') or not writes_for('contact', p_patient) then raise exception 'Only the people who keep this patient''s contact page invite anyone'; end if;
  perform pg_advisory_xact_lock(hashtext('family ' || p_patient));
  if p_role = 'Helper' then
    select person_id into old from person where kind = 'family' and role = 'Helper' and active and person_id like k || '-H%';
    if old is not null and (select name from person where person_id = old) = p_name then return old; end if;
    if old is not null then perform end_family(old); end if;
    k := k || '-H' || (select count(*) + 1 from person where person_id like k || '-H%'); end if;
  insert into person(person_id, name, role, branch, kind) select k, p_name, p_role, (select max(branch) from part where source = 'patients' and patient_id = p_patient), 'family' on conflict (person_id) do update set active = true, name = excluded.name;
  insert into care_team select k, p_patient, now_at from agency_clock on conflict (staff_id, patient_id) do update set from_at = least(care_team.from_at, excluded.from_at); return k; end $$;
-- And closes it, at once: every page open anywhere, every passkey and every code. A patient can do it to their helper.
create function end_family(p_person text) returns boolean language plpgsql security definer set search_path = public as $$
declare pid text; begin
  select patient_id into pid from care_team where staff_id = p_person; if not exists (select 1 from person where person_id = p_person and kind = 'family') then return false; end if;
  if not writes_for('contact', pid) and not ((me()).role = 'Patient' and my_patient() = pid and (select role from person where person_id = p_person) = 'Helper') then raise exception 'That sign-in isn''t yours to close'; end if;
  update person set active = false where person_id = p_person; delete from family_session where person_id = p_person; update passkey set ended = now() where person_id = p_person and ended is null; update family_try set used = true where person_id = p_person; return true; end $$;
create function end_helpers() returns int language sql security definer set search_path = public as $$
  select count(*) filter (where end_family(p.person_id))::int from person p join care_team t on t.staff_id = p.person_id where p.kind = 'family' and p.role = 'Helper' and p.active and t.patient_id = my_patient() and (me()).role = 'Patient' $$;
-- Somebody at a doctor's office or a hospital (HH-705). They read no record either. office() hands them the listed fields about the patients their own office sent, and nothing about how anybody did.
create function office(p_source text) returns table(key text, patient text, body jsonb) language plpgsql stable security definer set search_path = public as $$
#variable_conflict use_column
declare o text; f text[]; begin
  select m.office into o from me() m where m.kind = 'office'; select array_agg(field) into f from family_rule where role = 'Office' and source = p_source; if o is null or f is null then return; end if;
  return query with sent as (select w.patient_id p from worked_out w where w.source = 'referral-line' and w.body->>'office' = o)
    select w.record_key, w.patient_id, only_these(w.body, f) from worked_out w where p_source = 'referral-line' and w.source = p_source and w.body->>'office' = o
    union all select r.k, r.p, only_these(r.b, f) from (select p.record_key k, max(p.patient_id) p, merged(p.body order by p.known_at, p.part_id) b from part p
        where p_source <> 'referral-line' and p.source = p_source and p.patient_id in (select p from sent) and p.known_at <= (select now_at from agency_clock) and p.part_id not in (select part_id from set_aside) group by p.record_key) r
      where p_source = 'patients' or p_source = 'outside-request' and r.b->'asked_of'->>'office' = o and r.b->>'sent_at' is not null; end $$;
-- Whoever may ask that office for something may give one of its people a sign-in, or take it back.
create function keeps_office(p_office text) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from write_rule a, me() m where a.role = m.role and a.source = 'partner-seat' and (a.scope = 'all' or a.scope = 'branch' and m.branch = (select max(branch) from part where source = 'referral-offices' and record_key = p_office))) $$;
create function invite_office(p_office text, p_name text) returns text language plpgsql security definer set search_path = public as $$
declare k text; begin
  if not keeps_office(p_office) or not exists (select 1 from part where source = 'referral-offices' and record_key = p_office) then raise exception 'Only the people who look after this office give it a sign-in'; end if;
  perform pg_advisory_xact_lock(hashtext('office ' || p_office)); select 'OFFICE-' || p_office || '-' || count(*) + 1 into k from person where kind = 'office' and office = p_office;
  insert into person(person_id, name, role, branch, kind, office) values (k, p_name, 'Office', (select max(branch) from part where source = 'referral-offices' and record_key = p_office), 'office', p_office); return k; end $$;
create function end_office(p_person text) returns boolean language plpgsql security definer set search_path = public as $$
declare o text; begin
  select office into o from person where person_id = p_person and kind = 'office' and active; if o is null then return false; end if;
  if not keeps_office(o) then raise exception 'That sign-in isn''t yours to close'; end if;
  update person set active = false where person_id = p_person; delete from family_session where person_id = p_person; update family_try set used = true where person_id = p_person; return true; end $$;
do $$ declare t text; begin
  foreach t in array '{person,session,family_session,passkey,family_try,care_team,batch,log,notice,ai_use,ai_limit,outside,practice,device_sent,set_aside}'::text[] loop
    execute format('alter table %I enable row level security', t); execute format('create policy inside on %I for all using (not (select outsider())) with check (not (select outsider()))', t); end loop; end $$;
create policy myself on person for select using (person_id = (select (me()).person_id));
create policy myself on family_session for select using (person_id = (select (me()).person_id));
create policy myself on passkey for select using (person_id = (select (me()).person_id));
create policy myself on care_team for select using (staff_id = (select (me()).person_id));
create policy writes on log for insert with check (true);          -- what they did is written down like everyone else's

-- What the engine works out for the day the clock shows. It's thrown away and worked out again, so nothing here is anyone's record.
create table worked_out (source text not null, record_key text not null, patient_id text, branch text, body jsonb not null, at_clock timestamp not null, primary key (source, record_key));
create index on worked_out (patient_id, source);
create table worked_state (only_one boolean primary key default true check (only_one), at_clock timestamp, upto_part bigint not null default 0, epoch int not null default 0, version text not null default '', seconds numeric, counted boolean not null default false);          -- counted: whether the whole-agency counts are up to date too
insert into worked_state default values;
alter table worked_out enable row level security;
create policy seen on worked_out for select using (
  exists (select 1 from access_rule a where a.role = (select (me()).role) and a.source = worked_out.source and (a.scope = 'all'
    or (a.scope = 'branch' and worked_out.branch = (select (me()).branch))
    or (a.scope = 'mine' and worked_out.patient_id in (select t.patient_id from care_team t where t.staff_id = (select (me()).person_id) and t.from_at <= (select now_at from agency_clock))))));
-- Whoever has a concern can read it, whatever their job. So can whoever wrote it down, so they see it was answered.
create policy my_concern on worked_out for select using (source = 'concern' and (select (me()).person_id) is not null and (body->'owner'->>'person' = (select (me()).person_id) or body->'reports' @> jsonb_build_array(jsonb_build_object('taken_by', (select (me()).person_id)))));
create policy quiet on worked_out as restrictive for select using (source <> 'follow-line' or body->>'kind' is distinct from 'complaint' or (select handles_complaints()) or body->'owner'->>'person' = (select (me()).person_id));
-- A pattern in one person's work is for that person, and for whoever they answer to once it's due to be told (HH-666). No job reads these, whatever its rules say.
create policy my_work on worked_out for select using (source = 'own-pattern' and (body->>'person' = (select (me()).person_id) or body->'told' ? (select (me()).person_id)));
create policy my_answer on part for select using (source = 'pattern-answer' and known_at <= (select now_at from agency_clock) and split_part(record_key, ':', 1) = (select (me()).person_id));
create policy answers on part for insert with check (source = 'pattern-answer' and known_at = (select now_at from agency_clock) and split_part(record_key, ':', 1) = (select (me()).person_id));
-- Everything FAITH holds with one person's name on it, handed to that person and nobody else (HH-690). What's about their own work comes whole. A patient's record comes as its kind and its day,
-- and they open it the usual way if they still see that patient. A complaint or an incident never shows here, not even as a count, because somebody hurt by a nurse has to be safe saying so. The page says that to everybody, every time.
create function private_case(s text, k text) returns boolean language sql stable security definer set search_path = public as $$
  select s = any('{complaints,incidents,case}') or s in ('promise', 'conversation', 'communication-event') and hushed(case when s = 'communication-event' then split_part(k, ':', 1) else k end) $$;
create function my_file() returns table (place text, source text, key text, patient_id text, at timestamp, body jsonb) language sql stable security definer set search_path = public as $$
  with i as materialized (select person_id id, '%"' || person_id || '"%' named, '%' || name || '%' called from me() where kind = 'person'), k as materialized (select now_at from agency_clock),
  names as materialized (select distinct p.source, p.record_key from part p, i, k where p.known_at <= k.now_at and (p.body::text like i.named or p.body::text like i.called or p.record_key = i.id or p.record_key like i.id || ':%')),
  found as (select 'record' place, n.source, n.record_key key, p.* from names n cross join lateral (select max(q.patient_id) patient_id, max(q.known_at) at, merged(q.body order by q.known_at, q.part_id) body from part q, k
      where q.source = n.source and q.record_key = n.record_key and q.known_at <= k.now_at and not exists (select 1 from set_aside x where x.part_id = q.part_id)) p where p.body is not null and not private_case(n.source, n.record_key)
    union all select 'worked out', w.source, w.record_key, w.patient_id, w.at_clock, w.body from worked_out w, i where (w.body::text like i.named or w.body::text like i.called) and w.body::text not like '%"complaint%' and not private_case(w.source, w.record_key))
  select f.place, f.source, f.key, f.patient_id, f.at, case when f.source = any('{staff,credentials,training,time-off,payroll-weeks,sign-ins,chart-activity,staff-messages,on-call,own-pattern,pattern-answer}') then f.body
    else jsonb_strip_nulls(jsonb_build_object('day', left(coalesce(f.body->>'date', f.body->>'completed', f.body->>'taken', f.body->>'made_at', f.body->>'opened_at', f.body->>'at'), 10), 'kind', coalesce(f.body->>'visit_type', f.body->>'kind', f.body->>'reason_name'))) end from found f $$;
create policy works on worked_out for all using ((select (me()).kind) = 'part of FAITH') with check ((select (me()).kind) = 'part of FAITH');

alter table library enable row level security;
create policy read_it on library for select using (true);
-- The only way in. It closes the version before the day before the new one starts, so two versions never cover the same day.
create function add_rule(p_kind text, p_item text, p_starts date, p_says text, p_data jsonb, p_source text, p_where text, p_words text, p_why text) returns int language plpgsql security definer set search_path = public as $$
declare who person := me(); last library; n int; begin
  if who.role is null or who.role not in ('Founder','Administrator','Compliance lead') then raise exception 'Only the founder, an administrator or the compliance lead adds a version of a rule'; end if;
  perform pg_advisory_xact_lock(728);
  select * into last from library where kind = p_kind and item_id = p_item order by coalesce(starts_on, '-infinity') desc, version desc limit 1;
  if last.library_id is null then raise exception 'There''s no rule by that name'; end if;
  if p_starts is null then raise exception 'Choose the day the new version starts'; end if;
  if p_starts <= last.starts_on then raise exception 'Version % already starts on %. The new one has to start after that', last.version, to_char(last.starts_on, 'FMMon FMDD, YYYY'); end if;
  if coalesce(trim(p_source), '') = '' then raise exception 'Say where the new rule comes from'; end if;
  if coalesce(trim(p_says), '') = '' then raise exception 'Say what the rule is, in plain words'; end if;
  if coalesce(trim(p_why), '') = '' then raise exception 'Say why the rule changed'; end if;
  if exists (select 1 from jsonb_each(last.data) o where o.key !~ '^(address|manual_(where|words|source|address))$' and jsonb_typeof(p_data->o.key) is distinct from jsonb_typeof(o.value)) then raise exception 'The new version has to fill in everything the old one did'; end if;
  update library set ends_on = p_starts - 1 where library_id = last.library_id and coalesce(ends_on, 'infinity') >= p_starts;
  select max(version) + 1 into n from library where kind = p_kind and item_id = p_item;
  insert into library(kind, item_id, version, name, says, data, starts_on, source, where_in_source, exact_words, read_on, read_by, added_by, why)
    select p_kind, p_item, n, last.name, trim(p_says), p_data, p_starts, trim(p_source), nullif(trim(p_where), ''), nullif(trim(p_words), ''), now_at::date, 'Read by ' || who.name, who.person_id, trim(p_why) from agency_clock;
  return n;
end $$;
alter table preference enable row level security;
create policy own on preference for all using (person_id = (select (me()).person_id)) with check (person_id = (select (me()).person_id));
create view record with (security_invoker = true) as
  select source, record_key, max(patient_id) patient_id, max(branch) branch, min(known_at) first_known, max(known_at) last_known, merged(body order by known_at, part_id) body
  from part group by source, record_key;

create function set_clock(t timestamp) returns void language plpgsql security definer set search_path = public as $$
begin if (me()).role is distinct from 'Founder' then raise exception 'Only the founder moves the clock'; end if; update agency_clock set now_at = t; end $$;
create function stop_chart(stop boolean) returns void language plpgsql security definer set search_path = public as $$
begin if (me()).role is distinct from 'Founder' then raise exception 'Only the founder stops the made-up chart'; end if; update agency_clock set chart_stopped = case when stop then now_at end; end $$;
create function join_team(p_staff text, p_patient text) returns void language plpgsql security definer set search_path = public as $$
begin
  if not exists (select 1 from write_rule where role = (me()).role and source = 'visits' and (scope = 'all' or scope = 'branch'
    and exists (select 1 from part where source = 'patients' and patient_id = p_patient and branch = (me()).branch))) then raise exception 'Only the people who schedule for this branch put someone on a care team'; end if;
  insert into care_team select p_staff, p_patient, now_at from agency_clock on conflict (staff_id, patient_id) do update set from_at = least(care_team.from_at, excluded.from_at);
end $$;
-- When a person holds a visit, gives it to someone else or moves it, what the made-up data says happened to it later no longer applies.
create function own_visit(p_visit text) returns int language plpgsql security definer set search_path = public as $$
declare n int; t timestamp; pid text; br text; begin
  select now_at into t from agency_clock; select max(patient_id), max(branch) into pid, br from part where source = 'visits' and record_key = p_visit and known_at <= t;
  if not exists (select 1 from write_rule where role = (me()).role and source = 'visits' and (scope = 'all' or scope = 'branch' and br = (me()).branch)) and not exists (select 1 from care_team where staff_id = (me()).person_id and patient_id = pid) then raise exception 'Only the people who schedule for this branch change a visit'; end if;
  insert into set_aside select part_id, p_visit, t, (me()).person_id from part join batch b using (batch_id) where b.added_by = 'FAITH-LOADER' and patient_id = pid and known_at > t and (record_key = p_visit or body->>'visit_id' = p_visit
      or (source = 'assessments' and record_key in (select body->>'assessment_id' from part where source = 'visits' and record_key = p_visit))) on conflict do nothing;
  get diagnostics n = row_count; return n; end $$;
-- Which visits somebody has already said yes to. Everyone who was offered one can learn that much, and not who took it.
create function taken_slots(p_slots text[]) returns setof text language sql stable security definer set search_path = public as $$
  select body->>'slot' from (select 1 where not outsider()) y, (select merged(body order by known_at, part_id) body from part where source = 'visit-offer' and known_at <= (select now_at from agency_clock) group by record_key) o where body->>'state' = 'accepted' and body->>'slot' = any(p_slots) $$;
-- Taking an offered visit. Two people can say yes at the same moment, so the check and the yes happen together, one at a time for each visit and
-- each person's day. Says why not, or nothing when the visit is theirs. The scheduler who offered it can write down a yes said by phone.
create function take_offer(p_offer text) returns text language plpgsql security definer set search_path = public as $$
declare o jsonb; v jsonb; t timestamp; begin
  select now_at into t from agency_clock; select merged(body order by known_at, part_id) into o from part where source = 'visit-offer' and record_key = p_offer and known_at <= t;
  if o is null or not ((me()).person_id = o->>'to' or exists (select 1 from write_rule where role = (me()).role and source = 'visit-offer' and (scope = 'all' or scope = 'branch' and o->>'branch' = (me()).branch))) then raise exception 'That offer was made to someone else'; end if;
  perform pg_advisory_xact_lock(hashtext('slot ' || (o->>'slot'))); perform pg_advisory_xact_lock(hashtext('day ' || (o->>'to') || (o->>'day')));
  select merged(body order by known_at, part_id) into o from part where source = 'visit-offer' and record_key = p_offer and known_at <= t;
  if o->>'state' <> 'offered' then return o->>'state'; end if;
  if exists (select 1 from taken_slots(array[o->>'slot'])) then return 'filled'; end if;
  if o->>'expires' <= to_char(t, 'YYYY-MM-DD"T"HH24:MI') then return 'expired'; end if;
  if o->>'visit' is not null then select merged(body order by known_at, part_id) into v from part where source = 'visits' and record_key = o->>'visit' and known_at <= t; if v->>'status' <> 'scheduled' or v->>'staff_id' is distinct from o->>'from' or v->>'start' is not null then return 'changed'; end if; end if;
  if exists (select 1 from part where source = 'time-off' and body->>'staff_id' = o->>'to' and o->>'day' between body->>'from' and body->>'to' and known_at <= t) then return 'off'; end if;
  if o->>'start' is not null and exists (select 1 from (select record_key, merged(body order by known_at, part_id) b from part where source = 'visits' and known_at <= t and record_key in (select record_key from part where source = 'visits' and body->>'staff_id' = o->>'to') group by record_key) x
      where x.record_key is distinct from o->>'visit' and b->>'staff_id' = o->>'to' and b->>'status' in ('scheduled', 'done') and b->>'date' = o->>'day' and coalesce(b->>'start', b->>'planned_start') < o->>'end' and coalesce(b->>'end', b->>'planned_end') > o->>'start') then return 'busy'; end if;
  insert into care_team select o->>'to', o->>'patient', t on conflict (staff_id, patient_id) do update set from_at = least(care_team.from_at, excluded.from_at); return null; end $$;
-- A clinician reads their own visit whole, whatever their job lets them see of other people's.
create function my_visit(p_visit text) returns table(source text, record_key text, first_known timestamp, last_known timestamp, body jsonb) language sql stable security definer set search_path = public as $$
  with v as (select max(patient_id) pid, merged(body order by known_at, part_id) b from part where source = 'visits' and record_key = p_visit and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside)),
       mine as (select p.* from part p, v where v.b->>'staff_id' = (me()).person_id and p.patient_id = v.pid and p.known_at <= (select now_at from agency_clock) and p.part_id not in (select part_id from set_aside)
         and p.source in ('visit-entry','note-version','note-section','note-line','function-comparison','visit-entries'))
  select source, record_key, min(known_at), max(known_at), merged(body order by known_at, part_id) from mine group by source, record_key having merged(body order by known_at, part_id)->>'visit' = p_visit or (source = 'visit-entries' and record_key = p_visit) or (source = 'function-comparison' and record_key = p_visit || '-FC') or merged(body order by known_at, part_id)->>'visit_id' = p_visit $$;
create function my_notes() returns table(visit text) language sql stable security definer set search_path = public as $$
  select distinct p.body->>'visit' from part p join batch b using (batch_id) where p.source = 'visit-entry' and b.added_by = (me()).person_id and p.known_at <= (select now_at from agency_clock) and p.known_at > (select now_at from agency_clock) - interval '45 days' and p.body ? 'visit' $$;
-- Somebody reads the newest version of a note from their own visit, even after they leave the patient's team. An aide can't open the rest of the chart.
create function my_note(p_visit text) returns table(doc text, note jsonb, visit jsonb, patient text) language sql stable security definer set search_path = public as $$
  with v as (select max(patient_id) pid, merged(body order by known_at, part_id) b from part where source = 'visits' and record_key = p_visit and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside)),
       n as (select p.record_key, merged(p.body order by p.known_at, p.part_id) b, min(p.known_at) first_at from part p, v where v.b->>'staff_id' = (me()).person_id and p.source = 'documents' and p.patient_id = v.pid
         and p.known_at <= (select now_at from agency_clock) and p.part_id not in (select part_id from set_aside) group by p.record_key)
  select n.record_key, n.b, v.b, v.pid from n, v where n.b->>'visit_id' = p_visit and n.b->>'kind' like 'Visit note,%' order by n.first_at desc, n.record_key desc limit 1 $$;
create function my_unsigned() returns table(visit text, line jsonb) language sql stable security definer set search_path = public as $$
  select body->'record'->>1, body from worked_out where source = 'need-line' and body->>'kind' = 'note' and body->>'state' <> 'done' and body->'from_whom'->>'person' = (me()).person_id $$;
-- The writer's statement that an unsigned note is theirs, with today's date. The note stays as it was. Says why not, or nothing when it's signed.
create function sign_my_note(p_visit text, p_doc text, p_source text) returns text language plpgsql security definer set search_path = public as $$
declare n record; t timestamp; b bigint; begin
  perform pg_advisory_xact_lock(hashtext('note ' || p_visit)); select * into n from my_note(p_visit); select now_at into t from agency_clock;
  if n.doc is null then return 'not yours'; elsif n.doc <> p_doc then return 'newer'; elsif coalesce(n.note->>'signed_at', n.note->>'signed_time', n.note->>'attested') is not null then return 'signed'; end if;
  insert into batch(name, added_by, typed_by, records, parts) values ('A statement that the note is theirs', (me()).person_id, coalesce(nullif(current_setting('faith.typed_by', true), ''), (me()).person_id), 1, 1) returning batch_id into b;
  insert into part(source, record_key, patient_id, branch, known_at, body, batch_id) select 'documents', p_doc, n.patient, (select branch from part where patient_id = n.patient and branch is not null limit 1), t,
    jsonb_build_object('attested', jsonb_build_object('by', (me()).person_id, 'name', (me()).name, 'role', (me()).role, 'at', to_char(t, 'YYYY-MM-DD"T"HH24:MI:SS'), 'day', n.visit->>'date', 'patient', n.patient, 'source', p_source)), b;
  return null; end $$;
-- The number a new order gets: the next one in this patient's chart. The chart's own number comes back when it's the same doctor and day, so one order never becomes two.
create function order_number(p_patient text, p_day text, p_doctor text) returns text language plpgsql stable security definer set search_path = public as $$
declare n int; k text; t timestamp; r record; begin
  if outsider() then return null; end if; select now_at into t from agency_clock; select coalesce(max((regexp_match(record_key, '-O(\d+)$'))[1]::int), 0) + 1 into n from part where source = 'orders' and patient_id = p_patient and known_at <= t;
  k := p_patient || '-O' || lpad(n::text, 2, '0');
  select body into r from part where source = 'orders' and record_key = k order by known_at, part_id limit 1;
  if not found or (r.body->>'taken' = p_day and r.body->>'prescriber' = p_doctor) then return k; end if;
  return p_patient || '-F' || substr(md5(random()::text), 1, 6); end $$;
create function set_practice(p jsonb) returns void language plpgsql security definer set search_path = public as $$
begin if (me()).role is distinct from 'Founder' then raise exception 'Only the founder breaks the made-up phones'; end if; update practice set body = p; end $$;
create function make_visit(p_visit text) returns int language plpgsql security definer set search_path = public as $$
declare n int; t timestamp; pid text; begin
  select now_at into t from agency_clock; select max(patient_id) into pid from part where source = 'visits' and record_key = p_visit and known_at <= t;
  if (select merged(body order by known_at, part_id)->>'staff_id' from part where source = 'visits' and record_key = p_visit and known_at <= t) is distinct from (me()).person_id then raise exception 'Only the clinician whose visit it is can make it'; end if;
  insert into set_aside select part_id, p_visit, t, (me()).person_id from part join batch b using (batch_id) where b.added_by = 'FAITH-LOADER' and patient_id = pid and known_at > t and (record_key = p_visit or body->>'visit_id' = p_visit
      or (source = 'assessments' and record_key in (select body->>'assessment_id' from part where source = 'visits' and record_key = p_visit))) on conflict do nothing;
  get diagnostics n = row_count; return n; end $$;
create function outside_once(p_service text, p_key text, p_body jsonb) returns table(got jsonb, landed_at timestamp, fresh boolean) language plpgsql security definer set search_path = public as $$
declare n int; begin
  if outsider() then raise exception 'Only FAITH talks to anyone outside'; end if;
  insert into outside select p_service, p_key, now_at, p_body from agency_clock on conflict do nothing; get diagnostics n = row_count;
  return query select o.body, o.at_clock, n = 1 from outside o where o.service = p_service and o.key = p_key; end $$;
-- The next free chart number. It looks past the clock, because a number that shows up next week is already taken.
-- Which licenses on file had ended by a day. A scheduler learns that much and nothing else from anybody's file.
create function lapsed(p_day text) returns table(staff_id text, credential text, expires text) language sql stable security definer set search_path = public as $$
  select body->>'staff_id', body->>'credential', body->>'expires' from (select merged(body order by known_at, part_id) body from part where source = 'credentials' and known_at <= (select now_at from agency_clock) group by record_key) x
  where not outsider() and body->>'expires' < p_day and body->>'credential' ~* 'license|registry' and body->>'credential' !~* 'driver' $$;
create function next_patient() returns text language sql stable security definer set search_path = public as $$
  select 'MU-' || lpad(n, greatest(4, length(n)), '0') from (select (coalesce(max(substring(record_key from 4)::int), 0) + 1)::text n from part where source = 'patients' and record_key ~ '^MU-[0-9]+$') x where not outsider() $$;
create function ai_spend(p_what text, p_model text, p_cost numeric, p_month text) returns text language plpgsql security definer set search_path = public as $$
declare l ai_limit; used numeric; begin
  if outsider() then raise exception 'Nothing here spends money for a patient'; end if;
  select * into l from ai_limit for update;
  select coalesce(sum(cost),0) into used from ai_use where month = p_month and result = 'made';
  if used + p_cost > l.stop_at then
    insert into ai_use(month, what_for, model, cost, result) values (p_month, p_what, p_model, p_cost, 'stopped');
    insert into notice(to_whom, words, once_key) values ('Founder', 'AI practice runs have stopped for ' || p_month || '. The next call would pass $' || l.stop_at, 'stop ' || p_month || ' ' || l.stop_at) on conflict do nothing;
    return 'stopped';
  end if;
  insert into ai_use(month, what_for, model, cost, result) values (p_month, p_what, p_model, p_cost, 'made');
  if used + p_cost >= l.tell_at then
    insert into notice(to_whom, words, once_key) values ('Founder', 'AI use has reached $' || (used + p_cost) || ' in ' || p_month || '. It stops at $' || l.stop_at, 'tell ' || p_month || ' ' || l.tell_at) on conflict do nothing;
  end if;
  return 'made'; end $$;
create function ai_set_limits(t numeric, s numeric) returns void language plpgsql security definer set search_path = public as $$
begin if (me()).role is distinct from 'Founder' then raise exception 'Only the founder sets AI limits'; end if; update ai_limit set tell_at = t, stop_at = s; end $$;
"""

def grants(app):
    return f"""
revoke all on all tables in schema public from public; revoke execute on all functions in schema public from public;
grant usage on schema public to {app};
grant select on all tables in schema public to {app};
grant insert on log, part, batch to {app}; grant insert, update, delete on worked_out to {app}; grant update on worked_state to {app}; grant insert, update, delete on session to {app}; grant insert, update on preference to {app};
grant insert, update on device_sent, passkey, family_try to {app}; grant insert, update, delete on family_session to {app};
grant execute on function me(), my_file(), outsider(), my_patient(), only_these(jsonb,text[]), family(text,text), writes_for(text,text), invite_family(text,text,text), end_family(text), office(text), keeps_office(text), invite_office(text,text), end_office(text), end_helpers(), owns_case(text,text), offered(text), called_me(text), my_job(text), handles_complaints(), hushed(text), said_so_far(text), order_number(text,text,text), set_practice(jsonb), my_visit(text), my_notes(), my_note(text), my_unsigned(), sign_my_note(text,text,text), make_visit(text), own_visit(text), taken_slots(text[]), take_offer(text), outside_once(text,text,jsonb), add_rule(text,text,date,text,jsonb,text,text,text,text), set_clock(timestamp), stop_chart(boolean), join_team(text,text), next_patient(), lapsed(text), ai_spend(text,text,numeric,text), ai_set_limits(numeric,numeric), merged(jsonb), jsonb_concat(jsonb,jsonb) to {app};
"""
