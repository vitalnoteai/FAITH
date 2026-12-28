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
  login text unique, password_hash text, active boolean not null default true,
  password_at timestamptz, job_at timestamptz,          -- when somebody else last gave them a password, or their job
  first_until timestamptz);          -- A: set while somebody still has the first password an office gave them. Nothing opens for them until they pick their own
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
-- A place somebody saved on the practice agency: the clock, the last thing written, what was set aside and who was on whose care team.
create table place (place_id bigserial primary key, name text not null, clock_at timestamp not null, part_id bigint not null, aside bigint[] not null, team jsonb not null, saved_by text not null, saved_at timestamptz not null default clock_timestamp());
create table outside (service text not null, key text not null, at_clock timestamp not null, body jsonb not null, primary key (service, key));

create aggregate merged(jsonb) (sfunc = jsonb_concat, stype = jsonb, initcond = '{}');
-- A: the license or registry a job works under. The engine and the pages ask here, so there's one answer
create function license_for(p_role text) returns text language sql immutable as $$ select case p_role when 'RN' then 'Registered nurse license' when 'LPN' then 'Practical nurse license' when 'PT' then 'Physical therapist license' when 'PTA' then 'Physical therapist assistant license'
  when 'OT' then 'Occupational therapist license' when 'COTA' then 'Occupational therapy assistant license' when 'ST' then 'Speech therapist license' when 'MSW' then 'Social worker license' when 'AIDE' then 'Home health aide registry' end $$;
create function me() returns person language sql stable security definer set search_path = public as $$ select p from person p where person_id = current_setting('faith.person', true) and active $$;
create function typing() returns text language sql stable security definer set search_path = public as $$ select coalesce(nullif(current_setting('faith.typed_by', true), ''), (me()).person_id) $$;          -- whoever is really at the keyboard, whoever they work as

create function from_chart() returns text[] language sql immutable as $$ select '{visits,visit-entries,documents,orders,medicines,assessments,home-readings,hospital-stays,lab-and-imaging,supplies,electronic-visit-verification,chart-activity,patients,infections,incidents}'::text[] $$;          -- A: what comes out of the agency's chart, and stops when it does
alter table part enable row level security;
create policy seen on part for select using (
  known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside)
  -- While the chart isn't answering, nothing it learned since then has come in. What people wrote in FAITH itself is still here.
  and (known_at <= (select coalesce(chart_stopped, 'infinity') from agency_clock) or source <> all(from_chart()) or batch_id not in (select batch_id from batch where added_by = 'FAITH-LOADER'))
  and exists (select 1 from access_rule a where a.role = (select (me()).role) and a.source = part.source and (a.scope = 'all'
    or (a.scope = 'branch' and part.branch = (select (me()).branch))
    or (a.scope = 'mine' and part.patient_id in (select t.patient_id from care_team t where t.staff_id = (select (me()).person_id) and t.from_at <= (select now_at from agency_clock))))));
-- A message can always be read by the one it was sent to and the one who sent it, whatever their job. Nobody else gains anything from this.
create policy to_me on part for select using (source = 'message' and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside)
  and (select (me()).person_id) in (body->'to'->>'person', body->'about'->>'sent_by'));
-- A possible emergency can be opened by everyone who was called about it, and a job by whoever's job it is, whatever else they may read (HH-568).
create function called_me(k text) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from part where source = 'emergency' and record_key = k and part_id not in (select part_id from set_aside) and body->'called' @> jsonb_build_array(jsonb_build_object('person', (me()).person_id))) $$;
create policy my_emergency on part for select using (source = 'emergency' and part_id not in (select part_id from set_aside) and known_at <= (select now_at from agency_clock) and called_me(record_key));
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
  select coalesce((select body->>'owner_person' from part where source = s and record_key = k and body ? 'owner_person' and part_id not in (select part_id from set_aside) order by known_at desc, part_id desc limit 1) = (me()).person_id, false) $$;
create policy my_case on part for select using (source in ('complaints', 'incidents') and part_id not in (select part_id from set_aside) and known_at <= (select now_at from agency_clock) and owns_case(source, record_key));
-- Nobody writes on a private case that's already there unless they can open it, so nobody can make themselves its owner.
create function opens_case(s text, k text) returns boolean language sql stable security definer set search_path = public as $$
  select not exists (select 1 from part where source = s and record_key = k) or (me()).kind = 'part of FAITH' or owns_case(s, k) or exists (select 1 from access_rule where role = (me()).role and source = s and scope = 'all') $$;
create policy case_entry on part as restrictive for insert with check (source not in ('complaints', 'incidents') or opens_case(source, record_key));
-- An offer of a visit is seen and answered by the person it was made to, before the patient is theirs.
create function offered(k text) returns boolean language sql stable security definer set search_path = public as $$
  select coalesce((select body->>'to' from part where source = 'visit-offer' and record_key = k and body ? 'to' and part_id not in (select part_id from set_aside) order by part_id limit 1) = (me()).person_id, false) $$;
create policy my_offer on part for select using (source = 'visit-offer' and part_id not in (select part_id from set_aside) and known_at <= (select now_at from agency_clock) and offered(record_key));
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
  foreach t in array '{person,session,family_session,passkey,family_try,care_team,batch,log,notice,ai_use,ai_limit,outside,practice,device_sent,set_aside,place}'::text[] loop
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
      where q.source = n.source and q.record_key = n.record_key and q.known_at <= k.now_at and not exists (select 1 from set_aside x where x.part_id = q.part_id)) p where p.at is not null and not private_case(n.source, n.record_key)
    union all select 'worked out', w.source, w.record_key, w.patient_id, w.at_clock, w.body from worked_out w, i where (w.body::text like i.named or w.body::text like i.called) and w.body::text not like '%"complaint%' and not private_case(w.source, w.record_key))
  select f.place, f.source, f.key, f.patient_id, f.at, case when f.source = any('{staff,credentials,training,time-off,payroll-weeks,sign-ins,chart-activity,staff-messages,on-call,own-pattern,pattern-answer}') then f.body
    else jsonb_strip_nulls(jsonb_build_object('day', left(coalesce(f.body->>'date', f.body->>'completed', f.body->>'taken', f.body->>'made_at', f.body->>'opened_at', f.body->>'at'), 10), 'kind', coalesce(f.body->>'visit_type', f.body->>'kind', f.body->>'reason_name'))) end from found f $$;
create policy works on worked_out for all using ((select (me()).kind) = 'part of FAITH') with check ((select (me()).kind) = 'part of FAITH');

alter table library enable row level security;
create policy read_it on library for select using (true);
-- The only way in. It closes the version before the day before the new one starts, so two versions never cover the same day.
create function add_rule(p_kind text, p_item text, p_starts date, p_says text, p_data jsonb, p_source text, p_where text, p_words text, p_why text) returns int language plpgsql security definer set search_path = public as $$
declare who person := me(); last library; n int; b bigint; begin
  if who.role is null or who.role not in ('Founder','Administrator','Compliance lead') then raise exception 'Only the founder, an administrator or the compliance lead adds a version of a rule'; end if;
  perform pg_advisory_xact_lock(728);
  select * into last from library where kind = p_kind and item_id = p_item and library_id not in (select library_id from library_aside) order by coalesce(starts_on, '-infinity') desc, version desc limit 1;
  if last.library_id is null then raise exception 'There''s no rule by that name'; end if;
  if p_starts is null then raise exception 'Choose the day the new version starts'; end if;
  if p_starts <= last.starts_on then raise exception 'Version % already starts on %. The new one has to start after that', last.version, to_char(last.starts_on, 'FMMon FMDD, YYYY'); end if;
  if coalesce(trim(p_source), '') = '' then raise exception 'Say where the new rule comes from'; end if;
  if coalesce(trim(p_says), '') = '' then raise exception 'Say what the rule is, in plain words'; end if;
  if coalesce(trim(p_why), '') = '' then raise exception 'Say why the rule changed'; end if;
  if exists (select 1 from jsonb_each(last.data) o where o.key !~ '^(address|manual_(where|words|source|address))$' and jsonb_typeof(p_data->o.key) is distinct from jsonb_typeof(o.value)) then raise exception 'The new version has to fill in everything the old one did'; end if;
  update library set ends_on = p_starts - 1 where library_id = last.library_id and coalesce(ends_on, 'infinity') >= p_starts;
  select max(version) + 1 into n from library where kind = p_kind and item_id = p_item;
  insert into batch(name, added_by, typed_by, records, parts) values ('A new version of ' || last.name, who.person_id, coalesce(nullif(current_setting('faith.typed_by', true), ''), who.person_id), 1, 1) returning batch_id into b;
  insert into addition(batch_id, kind, how, lines, clock_at) select b, 'rule', 'typed', 1, now_at from agency_clock;
  insert into library(kind, item_id, version, name, says, data, starts_on, source, where_in_source, exact_words, read_on, read_by, added_by, why, batch_id, cut_id, cut_ends)
    select p_kind, p_item, n, last.name, trim(p_says), p_data, p_starts, trim(p_source), nullif(trim(p_where), ''), nullif(trim(p_words), ''), now_at::date, 'Read by ' || who.name, who.person_id, trim(p_why), b, last.library_id, last.ends_on from agency_clock;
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
  select body->>'slot' from (select 1 where not outsider()) y, (select merged(body order by known_at, part_id) body from part where source = 'visit-offer' and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside) group by record_key) o where body->>'state' = 'accepted' and body->>'slot' = any(p_slots) $$;
-- Taking an offered visit. Two people can say yes at the same moment, so the check and the yes happen together, one at a time for each visit and
-- each person's day. Says why not, or nothing when the visit is theirs. The scheduler who offered it can write down a yes said by phone.
create function take_offer(p_offer text) returns text language plpgsql security definer set search_path = public as $$
declare o jsonb; v jsonb; t timestamp; begin
  select now_at into t from agency_clock; select merged(body order by known_at, part_id) into o from part where source = 'visit-offer' and record_key = p_offer and known_at <= t and part_id not in (select part_id from set_aside);
  if o is null or not ((me()).person_id = o->>'to' or exists (select 1 from write_rule where role = (me()).role and source = 'visit-offer' and (scope = 'all' or scope = 'branch' and o->>'branch' = (me()).branch))) then raise exception 'That offer was made to someone else'; end if;
  perform pg_advisory_xact_lock(hashtext('slot ' || (o->>'slot'))); perform pg_advisory_xact_lock(hashtext('day ' || (o->>'to') || (o->>'day')));
  select merged(body order by known_at, part_id) into o from part where source = 'visit-offer' and record_key = p_offer and known_at <= t and part_id not in (select part_id from set_aside);
  if o->>'state' <> 'offered' then return o->>'state'; end if;
  if exists (select 1 from taken_slots(array[o->>'slot'])) then return 'filled'; end if;
  if o->>'expires' <= to_char(t, 'YYYY-MM-DD"T"HH24:MI') then return 'expired'; end if;
  if o->>'visit' is not null then select merged(body order by known_at, part_id) into v from part where source = 'visits' and record_key = o->>'visit' and known_at <= t; if v->>'status' <> 'scheduled' or v->>'staff_id' is distinct from o->>'from' or v->>'start' is not null then return 'changed'; end if; end if;
  if not exists (select 1 from person where person_id = o->>'to' and active and license_for(role) is not null) then return 'left'; end if;          -- A
  if exists (select 1 from lapsed(o->>'day') l where l.staff_id = o->>'to') then return 'license'; end if;          -- A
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
  select distinct case p.source when 'visits' then p.record_key else p.body->>'visit' end from part p join batch b using (batch_id) where p.source in ('visit-entry', 'note-version', 'visits') and b.added_by = (me()).person_id and p.known_at <= (select now_at from agency_clock) and p.known_at > (select now_at from agency_clock) - interval '45 days'
    and case p.source when 'visits' then p.body ? 'arrived' else p.body ? 'visit' end $$;          -- one they wrote something on, or got to and wrote nothing
-- Somebody reads the newest version of a note from their own visit, even after they leave the patient's team. An aide can't open the rest of the chart.
create function my_note(p_visit text) returns table(doc text, note jsonb, visit jsonb, patient text) language sql stable security definer set search_path = public as $$
  with v as (select max(patient_id) pid, merged(body order by known_at, part_id) b from part where source = 'visits' and record_key = p_visit and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside)),
       n as (select p.record_key, merged(p.body order by p.known_at, p.part_id) b, min(p.known_at) first_at from part p, v where v.b->>'staff_id' = (me()).person_id and p.source = 'documents' and p.patient_id = v.pid
         and p.known_at <= (select now_at from agency_clock) and p.part_id not in (select part_id from set_aside) group by p.record_key)
  select n.record_key, n.b, v.b, v.pid from n, v where n.b->>'visit_id' = p_visit and n.b->>'kind' like 'Visit note,%' order by exists (select 1 from n m where m.b->>'replaces' = n.record_key), n.first_at desc, n.record_key desc limit 1 $$;          -- the one nothing took the place of. Two in one minute don't go by the clock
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
create function save_place(p_name text) returns bigint language plpgsql security definer set search_path = public as $$
declare n bigint; begin
  if (me()).role is distinct from 'Founder' then raise exception 'Only the founder saves a place'; end if;
  insert into place (name, clock_at, part_id, aside, team, saved_by) select p_name, now_at, (select coalesce(max(part_id), 0) from part), coalesce((select array_agg(part_id) from set_aside), '{}'), (select coalesce(jsonb_agg(t), '[]') from care_team t), (me()).person_id from agency_clock returning place_id into n; return n; end $$;
-- Going back takes nothing out. What was written since is set aside, so it stays on record and counts for nothing. The log and what went to the stand-ins stay as they are.
create function go_to_place(p bigint) returns int language plpgsql security definer set search_path = public as $$
declare x place; n int; begin
  if (me()).role is distinct from 'Founder' then raise exception 'Only the founder goes back to a place'; end if;
  select * into x from place where place_id = p; if not found then return null; end if;
  delete from set_aside where part_id <= x.part_id and not part_id = any(x.aside);
  insert into set_aside select part_id, record_key, x.clock_at, (me()).person_id from part where part_id > x.part_id on conflict do nothing; get diagnostics n = row_count;
  delete from care_team; insert into care_team select * from jsonb_populate_recordset(null::care_team, x.team);
  perform back_to(x.state);
  update agency_clock set now_at = x.clock_at, chart_stopped = null; update worked_state set epoch = epoch + 1, version = '', upto_part = 0; return n; end $$;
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
-- What somebody added without code, who and when, and one batch taken back out (HH-728). Taking out sets aside and never deletes.
create table addition (batch_id bigint primary key references batch, kind text not null, how text not null check (how in ('typed','file','fax')), file_name text, lines int not null default 0, clock_at timestamp not null,
  team jsonb not null default '[]', before jsonb, checked jsonb, out_at timestamp, out_by text references person, out_why text, out_parts int);          -- team: who joined whose care team because of it. before and checked: the flags on the first patients, before it went in and when somebody last looked
alter table library add batch_id bigint references batch, add cut_id bigint references library, add cut_ends date;          -- the version it cut short, and when that one ended before
create table library_aside (library_id bigint primary key references library, batch_id bigint not null references batch);
create policy inside on addition for all using ((select (me()).role) in ('Founder','Administrator')) with check ((select (me()).role) in ('Founder','Administrator')); alter table addition enable row level security;
create policy inside on library_aside for select using (not (select outsider())); alter table library_aside enable row level security;
drop policy read_it on library; create policy read_it on library for select using (library_id not in (select library_id from library_aside));
create or replace function only_ends_sooner() returns trigger language plpgsql as $$ begin
  if current_setting('faith.taking_out', true) = 'yes' and to_jsonb(new) - 'ends_on' = to_jsonb(old) - 'ends_on' then return new; end if;          -- only take_out sets this, and the app can't change the library any other way
  if to_jsonb(new) - 'ends_on' <> to_jsonb(old) - 'ends_on' or new.ends_on is null or new.ends_on > coalesce(old.ends_on, 'infinity') then raise exception 'A version of a rule never changes. Add a new one instead'; end if;
  return new; end $$;
create function may_add() returns person language plpgsql stable security definer set search_path = public as $$ declare who person := me(); begin
  if who.role is null or who.role not in ('Founder','Administrator') then raise exception 'Only the founder or an administrator adds to the agency'; end if; return who; end $$;
-- A visit type or a payer rule the library doesn't have yet. A later version of one goes through add_rule.
create function add_item(p_batch bigint, p_kind text, p_item text, p_name text, p_starts date, p_says text, p_data jsonb, p_source text, p_words text) returns void language plpgsql security definer set search_path = public as $$
declare who person := may_add(); begin
  if p_kind not in ('visit type','payer rule') then raise exception 'Only a visit type or a payer rule can be new here'; end if;
  perform pg_advisory_xact_lock(728);
  if exists (select 1 from library where kind = p_kind and item_id = p_item and library_id not in (select library_id from library_aside)) then raise exception 'There''s already one of those. Add a new version of it in the rule library'; end if;
  if p_starts is null then raise exception 'Choose the first day it counts'; end if;
  if '' in (coalesce(trim(p_name), ''), coalesce(trim(p_says), ''), coalesce(trim(p_source), '')) then raise exception 'It needs a name, what it says and where it comes from'; end if;
  insert into library(kind, item_id, version, name, says, data, starts_on, source, exact_words, read_on, read_by, added_by, why, batch_id)
    select p_kind, p_item, (select coalesce(max(version), 0) + 1 from library where kind = p_kind and item_id = p_item), trim(p_name), trim(p_says), p_data, p_starts, trim(p_source), nullif(trim(p_words), ''), now_at::date, 'Read by ' || who.name, who.person_id, 'New here', p_batch from agency_clock; end $$;
-- Somebody new on the staff. They have no sign-in, so nothing opens for them until somebody gives them one.
create function add_person(p_id text, p_name text, p_role text, p_branch text) returns void language plpgsql security definer set search_path = public as $$ begin
  perform may_add(); if p_role in ('Founder', 'Part of FAITH', 'Patient', 'Helper', 'Office') or not exists (select 1 from access_rule where role = p_role) then raise exception 'That isn''t a job here'; end if;
  if not may_give(p_role) then raise exception 'Your job can''t give anybody that one'; end if;
  insert into person(person_id, name, role, branch, kind) values (p_id, p_name, p_role, p_branch, 'person'); end $$;
create function add_team(p_batch bigint, p_staff text, p_patient text) returns void language plpgsql security definer set search_path = public as $$ declare n int; begin
  perform may_add(); insert into care_team select p_staff, p_patient, now_at from agency_clock on conflict do nothing; get diagnostics n = row_count;
  if n = 1 then update addition set team = team || jsonb_build_array(jsonb_build_array(p_staff, p_patient)) where batch_id = p_batch; end if; end $$;
-- The next free number after a prefix. It looks past the clock and at what was taken out, so a number is never used twice.
create function next_number(p_prefix text) returns int language sql stable security definer set search_path = public as $$
  select coalesce(max(substr(k, length(p_prefix) + 1)::int), 0) + 1 from (select record_key k from part union all select person_id from person) x where not outsider() and starts_with(k, p_prefix) and substr(k, length(p_prefix) + 1) ~ '^\d{1,8}$' $$;
-- What a batch started: records nobody had before it.
create function born_in(p_batch bigint) returns table(source text, record_key text) language sql stable security definer set search_path = public as $$
  select distinct p.source, p.record_key from part p where p.batch_id = p_batch and (select (me()).role) in ('Founder', 'Administrator') and not exists (select 1 from part q where q.source = p.source and q.record_key = p.record_key and q.batch_id <> p_batch and q.part_id < p.part_id and q.part_id not in (select part_id from set_aside)) $$;
-- Everything that goes when a batch comes out: its own parts, what was added since to a record it started, and everything about a patient it brought in.
create function goes_with(p_batch bigint) returns setof part language sql stable security definer set search_path = public as $$
  with born as materialized (select * from born_in(p_batch)) select p.* from part p where p.batch_id = p_batch and p.part_id not in (select part_id from set_aside) $$;          -- workflows, below, has the whole of it
-- A batch with nothing left in it, because everything it brought was about somebody another batch brought in and that one came out.
create function went_with() returns table(batch_id bigint, went bigint) language sql stable security definer set search_path = public as $$
  select b.batch_id, max(substr(s.visit, 7)::bigint) from set_aside s join part p using (part_id) join batch b using (batch_id) where s.visit ~ '^batch [0-9]+$' and not outsider() group by b.batch_id, b.parts having count(*) >= b.parts and max(substr(s.visit, 7)::bigint) <> b.batch_id $$;
create function take_out(p_batch bigint, p_why text) returns int language plpgsql security definer set search_path = public as $$
declare who person := may_add(); t timestamp; b batch; a addition; n int; m int; r library; begin
  perform pg_advisory_xact_lock(728); select now_at into t from agency_clock; select * into b from batch where batch_id = p_batch; select * into a from addition where batch_id = p_batch;
  if b.batch_id is null or a.batch_id is null and b.name <> 'A referral packet' then raise exception 'That didn''t come in as a batch, so it can''t be taken out as one'; end if;
  if a.out_at is not null then raise exception 'That batch was already taken out'; end if;
  if coalesce(trim(p_why), '') = '' then raise exception 'Say why it''s coming out'; end if;
  if a.batch_id is null then insert into addition(batch_id, kind, how, lines, clock_at) values (p_batch, 'packet', 'fax', 1, coalesce((select min(known_at) from part where batch_id = p_batch), t)) returning * into a; end if;
  if exists (select 1 from library x join library y on y.cut_id = x.library_id where x.batch_id = p_batch and y.library_id not in (select library_id from library_aside)) then raise exception 'A later version follows this rule. Take that batch out first'; end if;
  update person set active = false where person_id in (select record_key from born_in(p_batch) where source = 'staff') or kind = 'family' and person_id in (select staff_id from care_team where patient_id in (select record_key from born_in(p_batch) where source = 'patients'));
  delete from session s using person p where not p.active and p.person_id in (s.person_id, s.acts_as); delete from family_session f using person p where not p.active and p.person_id = f.person_id;          -- and whoever it brought in is signed out everywhere, that minute
  update passkey k set ended = now() from person p where not p.active and p.person_id = k.person_id and k.ended is null; update family_try y set used = true from person p where not p.active and p.person_id = y.person_id and not y.used;
  insert into set_aside select part_id, 'batch ' || p_batch, t, who.person_id from goes_with(p_batch) on conflict do nothing; get diagnostics n = row_count;
  delete from care_team c using jsonb_array_elements(a.team) x where c.staff_id = x->>0 and c.patient_id = x->>1 and not exists (select 1 from part p where p.source = 'visits' and p.patient_id = c.patient_id and p.body->>'staff_id' = c.staff_id and p.part_id not in (select part_id from set_aside));
  delete from care_team where staff_id in (select record_key from born_in(p_batch) where source = 'staff');          -- somebody it brought in has no patients once it's out. Visits still in their name show on the schedule as nobody's
  perform set_config('faith.taking_out', 'yes', true);
  for r in select * from library where batch_id = p_batch loop insert into library_aside values (r.library_id, p_batch); update library set ends_on = r.cut_ends where library_id = r.cut_id; n := n + 1; end loop;
  perform set_config('faith.taking_out', '', true);
  update addition set out_at = t, out_by = who.person_id, out_why = trim(p_why), out_parts = n where batch_id = p_batch; update worked_state set version = 'none'; return n; end $$;
-- One agency's records brought in from another system (AD09, HH-726). Until somebody says yes, nobody's eyes see a row of it, FAITH's own included.
create table import_run (batch_id bigint primary key references batch, source text not null, mapping text not null, started_at timestamptz not null default now(), seconds int, brought jsonb not null, made jsonb not null, unread jsonb not null, checks jsonb not null,          -- brought: each table with the rows in the file, read and used. made: each kind of record. unread: what couldn't be read, by table and field
  settled jsonb not null default '{}', live_at timestamptz, live_by text references person);          -- settled: who said to go ahead without each thing that wasn't read
create policy inside on import_run for all using ((select (me()).role) in ('Founder','Administrator')) with check ((select (me()).role) in ('Founder','Administrator')); alter table import_run enable row level security;
create function not_live() returns bigint[] language sql stable security definer set search_path = public as $$ select coalesce(array_agg(batch_id), '{}') from import_run where live_at is null $$;
-- Who has no license their job needs on a day: it ended, or there's none on file. A scheduler learns that much and nothing else from anybody's file.
create function lapsed(p_day text) returns table(staff_id text, credential text, expires text) language sql stable security definer set search_path = public as $$
  -- A: the license their job needs today, the latest one on file, and nothing somebody set aside by going back to a saved place
  select p.person_id, license_for(p.role), max(x.body->>'expires') from person p left join (select merged(body order by known_at, part_id) body from part where source = 'credentials' and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside) and batch_id <> all ((select not_live())::bigint[]) group by record_key) x
    on p.person_id = x.body->>'staff_id' and x.body->>'credential' = license_for(p.role) where not outsider() and p.kind = 'person' and p.active and license_for(p.role) is not null group by 1, 2 having coalesce(max(x.body->>'expires'), '') < p_day $$;          -- nobody has one on file is the same as one that ended, with no day
create function import_counts(p_batch bigint) returns table (what text, n bigint) language plpgsql stable security definer set search_path = public as $$ begin perform may_add(); return query select source, count(distinct record_key) from part where batch_id = p_batch group by 1; end $$;          -- how many and nothing else, while the rows themselves are still hidden
create policy not_live_yet on part as restrictive for select using (coalesce(batch_id <> all ((select not_live())::bigint[]), false));          -- inside coalesce so it isn't planned around: in an agency that came in as one batch the planner would take it that nothing is left, and read one patient at a time
create function go_live(p_batch bigint) returns void language plpgsql security definer set search_path = public as $$ declare who person := may_add(); r import_run; begin
  select * into r from import_run where batch_id = p_batch for update; if r.batch_id is null then raise exception 'There''s no import by that number'; end if;
  if r.live_at is not null then raise exception 'It''s live already'; end if;
  if exists (select 1 from jsonb_array_elements(r.checks) x where not (x->>'ok')::boolean) then raise exception 'The counts don''t match the file'; end if;
  if exists (select 1 from jsonb_array_elements(r.unread) x where not r.settled ? (x->>'id')) then raise exception 'Something that couldn''t be read is still waiting for an answer'; end if;
  update import_run set live_at = now(), live_by = who.person_id where batch_id = p_batch; 
  -- everybody the import brought works here now, but nobody its own file says has left, and nobody who was here before and was switched off
  update person set active = true where kind = 'person' and person_id in (select record_key from part where batch_id = p_batch and source = 'staff') and not exists (select 1 from part q where q.source = 'staff' and q.record_key = person_id and (q.batch_id < p_batch or q.batch_id = p_batch and q.body->>'left_on' <= (select now_at::date::text from agency_clock)));
  update worked_state set version = 'none'; end $$;
-- An agency that's leaving (HH-692). While one of these stands nobody changes a record here, so what was exported stays all there is.
create table leaving (leaving_id bigint generated always as identity primary key, folder text not null, made_at timestamptz not null default now(), made_by text not null references person, upto_part bigint not null, mark text not null, opened_at timestamptz, opened_by text references person, stopped_at timestamptz, stopped_by text references person);
create policy inside on leaving for all using ((select (me()).role) in ('Founder','Administrator')) with check ((select (me()).role) in ('Founder','Administrator')); alter table leaving enable row level security;
create policy keeps_private on leaving for select using (exists (select 1 from access_rule where role = (select (me()).role) and source = 'complaints'));          -- whoever opens private cases takes those files, because the administrator's job doesn't
create function is_leaving() returns boolean language sql stable security definer set search_path = public as $$ select exists (select 1 from leaving where stopped_at is null) $$;
create policy leaving on part as restrictive for insert with check (not (select is_leaving()));
create function not_while_leaving() returns trigger language plpgsql security definer set search_path = public as $$ begin
  if is_leaving() then raise insufficient_privilege using message = 'An export of everything is waiting, so nobody can change a record here'; end if; return coalesce(new, old); end $$;
create trigger waits before insert or update or delete on set_aside for each row execute function not_while_leaving(); create trigger waits before insert or update or delete on care_team for each row execute function not_while_leaving();
create trigger waits before insert or update or delete on library for each row execute function not_while_leaving(); create trigger waits before insert or update or delete on library_aside for each row execute function not_while_leaving();
-- Two people leave together. A password somebody else made after the export, or a job they gave after it, isn't a second person.
create function second_person() returns trigger language plpgsql security definer set search_path = public as $$ declare who person := me(); begin
  if new.opened_at is null or old.opened_at is not null then return new; end if;
  if who.role is distinct from 'Administrator' or typing() <> who.person_id then raise exception 'An administrator at the agency confirms it, signed in as themselves'; end if;
  if greatest(who.password_at, who.job_at) > least(old.made_at, now() - interval '7 days') then raise exception 'Somebody gave you this password or this job less than a week ago, or after the export was made. Another administrator has to confirm it, or you do in a week with a new export'; end if; return new; end $$;
create trigger second before update on leaving for each row execute function second_person();
-- What a saved place remembers besides the records: the rules, the batches and who works here. Going back puts all three where they were, and takes nothing out for good.
alter table place add state jsonb not null default '{}';
create function remember_place() returns trigger language plpgsql security definer set search_path = public as $$ begin
  new.state := jsonb_build_object('batch', (select coalesce(max(batch_id), 0) from batch), 'out', (select coalesce(jsonb_agg(batch_id), '[]') from addition where out_at is not null), 'rule', (select coalesce(max(library_id), 0) from library), 'rules_out', (select coalesce(jsonb_agg(library_id), '[]') from library_aside),
    'ends', (select coalesce(jsonb_object_agg(library_id, ends_on), '{}') from library), 'people', (select coalesce(jsonb_object_agg(person_id, jsonb_build_object('active', active, 'role', role, 'branch', branch)), '{}') from person)); return new; end $$;
create trigger remember before insert on place for each row execute function remember_place();
create function back_to(s jsonb) returns void language plpgsql security definer set search_path = public as $$ begin
  if (me()).role is distinct from 'Founder' then raise exception 'Only the founder goes back to a place'; end if;
  insert into library_aside select library_id, batch_id from library where library_id > (s->>'rule')::bigint and batch_id is not null on conflict do nothing;
  delete from library_aside where library_id <= (s->>'rule')::bigint and not to_jsonb(library_id) <@ (s->'rules_out');
  perform set_config('faith.taking_out', 'yes', true); update library set ends_on = (s->'ends'->>library_id::text)::date where s->'ends' ? library_id::text and ends_on is distinct from (s->'ends'->>library_id::text)::date; perform set_config('faith.taking_out', '', true);
  update addition a set out_at = c.now_at, out_by = (me()).person_id, out_why = 'Cody went back to a place saved before it', out_parts = (select count(*) from part p where p.batch_id = a.batch_id) from agency_clock c where a.batch_id > (s->>'batch')::bigint and a.out_at is null;
  update addition set out_at = null, out_by = null, out_why = null, out_parts = null where batch_id <= (s->>'batch')::bigint and out_at is not null and not to_jsonb(batch_id) <@ (s->'out');
  update person set active = coalesce((s->'people'->person_id->>'active')::boolean, false), role = coalesce(s->'people'->person_id->>'role', role), branch = case when s->'people' ? person_id then s->'people'->person_id->>'branch' else branch end where kind <> 'part of FAITH'; end $$;
-- One press, once. Each form carries a number of its own, and this is what came of it, so a dropped line or a second press never does the same thing twice. Nobody sees anybody else's.
create table did_once (key text primary key, person_id text not null references person, path text not null, words text, state text not null default 'working' check (state in ('working','done','no','broke')), code int, said text, went_to text, clock_at timestamp not null, at timestamptz not null default clock_timestamp(), ended_at timestamptz);
create policy own on did_once for all using (person_id = (select (me()).person_id) and not (select outsider())) with check (person_id = (select (me()).person_id) and not (select outsider())); alter table did_once enable row level security;
create index on did_once (person_id, at);
-- The chart stops for hours and starts again (HH-691). What FAITH's own people wrote about a visit meanwhile stands, and the chart's copy of the same visit is set aside, so nothing is there twice. Where the two differ, a person says which one is right.
create function chart_back() returns table(visit text, patient text, branch text, here jsonb, chart jsonb, other text) language plpgsql security definer set search_path = public as $$
#variable_conflict use_column
declare off timestamp; t timestamp; r record; o record; ours bigint[]; begin
  if (me()).role is distinct from 'Founder' then raise exception 'Only the founder starts the made-up chart again'; end if;
  select chart_stopped, now_at into off, t from agency_clock; if off is null or off > t then return; end if;
  select array_agg(batch_id) into ours from batch where added_by = 'FAITH-LOADER';
  for r in select p.record_key k, max(p.patient_id) pid, max(p.branch) br, not exists (select 1 from part q where q.source = 'visits' and q.record_key = p.record_key and q.batch_id = any(ours)) made_here from part p
      where p.source = 'visits' and p.known_at between off and t and p.batch_id <> all(ours) and p.part_id not in (select part_id from set_aside) and p.body ?| '{status,start,end,staff_id,date}' group by p.record_key order by 1 loop
    visit := r.k; patient := r.pid; branch := r.br; other := null; chart := null;
    select merged(body order by known_at, part_id) into here from part p where source = 'visits' and record_key = r.k and known_at <= t and part_id not in (select part_id from set_aside) and (known_at <= off or batch_id <> all(ours));
    if r.made_here then          -- a visit somebody added in FAITH. The chart may have gained the same one under its own number
      select record_key k, merged(body order by known_at, part_id) b into o from part p where source = 'visits' and patient_id = r.pid and batch_id = any(ours) and part_id not in (select part_id from set_aside) and known_at <= t group by record_key
        having min(known_at) > off and merged(body order by known_at, part_id)->>'date' = here->>'date' and merged(body order by known_at, part_id)->>'discipline' = here->>'discipline' order by record_key limit 1;
      if found then other := o.k; chart := o.b; end if;
    elsif exists (select 1 from part p where source = 'visits' and record_key = r.k and batch_id = any(ours) and known_at > off and known_at <= t) then
      select merged(body order by known_at, part_id) into chart from part p where source = 'visits' and record_key = r.k and batch_id = any(ours) and known_at <= t;
    end if;
    insert into set_aside select part_id, 'chart ' || coalesce(other, r.k), t, (me()).person_id from part p where batch_id = any(ours) and patient_id = r.pid and known_at > off and known_at <= t
      and (record_key = coalesce(other, r.k) or body->>'visit_id' = coalesce(other, r.k) or source = 'assessments' and record_key in (select body->>'assessment_id' from part where source = 'visits' and record_key = coalesce(other, r.k))) on conflict do nothing;
    return next;
  end loop; end $$;
-- Somebody said the chart is the one that's right. Its papers come in under that person's name when nobody charted the visit in FAITH. A note a clinician signed here always stays, and the chart's copy of it never comes in beside it.
create function chart_was_right(p_visit text, p_since timestamp) returns int language plpgsql security definer set search_path = public as $$
declare n int; pid text; br text; t timestamp; b bigint; begin
  select now_at into t from agency_clock; select max(patient_id), max(branch) into pid, br from part where source = 'visits' and record_key = p_visit;
  if not exists (select 1 from write_rule where role = (me()).role and source = 'visits' and (scope = 'all' or scope = 'branch' and br = (me()).branch)) then raise exception 'Only the people who schedule for this branch settle a visit'; end if;
  if exists (select 1 from part p join batch x using (batch_id) where p.source in ('documents', 'note-version') and p.patient_id = pid and p_visit in (p.body->>'visit_id', p.body->>'visit') and x.added_by <> 'FAITH-LOADER' and p.part_id not in (select part_id from set_aside)) then return 0; end if;
  insert into batch(name, added_by, typed_by, records, parts) values ('What the chart said about a visit', (me()).person_id, coalesce(nullif(current_setting('faith.typed_by', true), ''), (me()).person_id), 1, 1) returning batch_id into b;
  insert into part(source, record_key, patient_id, branch, known_at, body, batch_id) select p.source, p.record_key, p.patient_id, p.branch, t, p.body, b from part p join set_aside a using (part_id)
    where p.patient_id = pid and p.known_at > p_since and p.known_at <= t and a.at >= p_since and a.visit in ('chart ' || p_visit, p_visit) order by p.known_at, p.part_id; get diagnostics n = row_count;
  delete from set_aside a using part p where p.part_id = a.part_id and p.patient_id = pid and p.known_at > t and a.at >= p_since and a.visit = p_visit;          -- what it says later about this visit counts again
  return n; end $$;

-- Whether the staff record behind somebody still counts. It doesn't while the import they came in waits for its yes, or once the batch they came in was taken out.
create function on_file(p_person text) returns boolean language sql stable security definer set search_path = public as $$
  select not exists (select 1 from part where source = 'staff' and record_key = p_person) or exists (select 1 from part where source = 'staff' and record_key = p_person and part_id not in (select part_id from set_aside) and batch_id <> all ((select not_live())::bigint[])) $$;
-- A: people starting, changing jobs and leaving, and their sign-ins (AD02). What somebody may see follows their job in access_rule. Nothing here is a list anybody keeps by hand.
-- Nobody hands out more than they have themselves (HH-310): the founder may give any job, the administrator any but their own and the ones that open private cases, and human resources the ones that don't run the whole agency.
-- Whoever makes a first password could use it before the person does, so FAITH tells the people who look after privacy each time one replaces a password somebody had.
create function may_give(p_role text) returns boolean language sql stable security definer set search_path = public as $$
  select coalesce(case (me()).role when 'Founder' then p_role <> 'Founder' when 'Administrator' then p_role not in ('Founder', 'Administrator') and not exists (select 1 from access_rule t where t.role = p_role and t.source in ('complaints', 'incidents') and not exists (select 1 from access_rule m where m.role = 'Administrator' and m.source = t.source))
    when 'Human resources lead' then p_role <> all('{Founder,Administrator,Director of nursing,Quality lead,Compliance lead,Privacy officer,Finance lead,Billing lead,Human resources lead,Information systems lead}'::text[]) end, false)
    and exists (select 1 from access_rule where role = p_role) and p_role <> 'Part of FAITH' $$;
create function start_person(p_name text, p_role text, p_branch text, p_hash text) returns text language plpgsql security definer set search_path = public as $$
declare k text; begin
  if not may_give(p_role) then raise exception 'Your job can''t give anybody that one'; end if;
  perform pg_advisory_xact_lock(hashtext('people')); select 'EMP-' || lpad((coalesce(max(substring(person_id from 5)::int), 0) + 1)::text, 3, '0') into k from person where person_id ~ '^EMP-[0-9]+$';
  insert into person(person_id, name, role, branch, kind, login, password_hash, first_until, password_at, job_at) values (k, p_name, p_role, p_branch, 'person', lower(k), p_hash, now() + interval '7 days', now(), now()); return k; end $$;
create function whose_job(p_person text) returns person language plpgsql stable security definer set search_path = public as $$
declare p person; begin
  select * into p from person where person_id = p_person and kind = 'person';
  if p.person_id is null then raise exception 'Nobody here has that number'; end if; if not on_file(p_person) then raise exception 'Their staff record isn''t on file here now, so there''s nothing to change'; end if;
  if p_person in ((me()).person_id, current_setting('faith.typed_by', true)) then raise exception 'You can''t do that for yourself. Somebody else has to'; end if; return p; end $$;
create function change_person(p_person text, p_role text, p_branch text) returns void language plpgsql security definer set search_path = public as $$
declare p person := whose_job(p_person); begin
  if not may_give(p.role) or not may_give(p_role) then raise exception 'Your job can''t move somebody between those two'; end if;
  if not p.active then raise exception 'They don''t work here now. Turn their sign-in on first'; end if;
  if license_for(p_role) is not null and not exists (select 1 from (select merged(body order by known_at, part_id) b from part where source = 'credentials' and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside) group by record_key) x
      where b->>'staff_id' = p_person and b->>'credential' = license_for(p_role) and b->>'expires' >= (select to_char(now_at, 'YYYY-MM-DD') from agency_clock)) then raise exception 'That job needs a % that hasn''t ended. Put it on file first', lower(license_for(p_role)); end if;
  update person set role = p_role, branch = p_branch, job_at = case when role = p_role then job_at else now() end where person_id = p_person; end $$;
-- Off is quick, because a lost phone can't wait. On again, or a new password, takes somebody who could give them the job
create function sign_in_off(p_person text) returns int language plpgsql security definer set search_path = public as $$
declare p person := whose_job(p_person); n int; begin
  if not (may_give(p.role) or (me()).role = 'Information systems lead' and p.role not in ('Founder', 'Administrator')) then raise exception 'That sign-in isn''t yours to turn off'; end if;
  update person set active = false where person_id = p_person; delete from session where person_id = p_person or acts_as = p_person; get diagnostics n = row_count; return n; end $$;
create function sign_in_on(p_person text) returns void language plpgsql security definer set search_path = public as $$
declare p person := whose_job(p_person); begin if not may_give(p.role) then raise exception 'That sign-in isn''t yours to turn on'; end if; update person set active = true where person_id = p_person; end $$;
create function first_password(p_person text, p_hash text) returns void language plpgsql security definer set search_path = public as $$
declare p person := whose_job(p_person); begin
  if not may_give(p.role) then raise exception 'You can''t give that person a password'; end if; if not p.active then raise exception 'Their sign-in is off. Turn it on first'; end if;
  update person set login = coalesce(login, lower(person_id)), password_hash = p_hash, first_until = now() + interval '7 days', password_at = now() where person_id = p_person;          -- somebody added from a file has no sign-in name until now
  delete from session where person_id = p_person or acts_as = p_person; end $$;
create function my_password(p_hash text) returns void language sql security definer set search_path = public as $$ update person set password_hash = p_hash, first_until = null where person_id = current_setting('faith.typed_by', true) and kind = 'person' and active and first_until > now() $$;
-- Nobody writes down their own license, or changes their own staff record. And the second look at two charts comes from somebody who didn't take the first (AD05)
create function about_me(p_source text, p_key text, b jsonb) returns boolean language sql stable security definer set search_path = public as $$
  select case when p_source = 'match' then b ? 'decided_by' and not case when d->'first' is null then not d ? 'second' and (b ? 'undone_at') when was->'first' is null then not d ? 'second' and d->'first'->>'person' = w[1]
      else d->'first' = was->'first' and d->'second'->>'person' = w[1] and not coalesce(d->'first'->>'person' = any(w) or d->'first'->>'typed_by' = any(w), false) end
    else p_key = any(w) or coalesce(b->>'staff_id' = any(w), false) or exists (select 1 from part where source = p_source and record_key = p_key and body->>'staff_id' = any(w)) end from (select array[(me()).person_id, coalesce(nullif(current_setting('faith.typed_by', true), ''), (me()).person_id)] w, b->'decided_by' d, (select merged(body order by known_at, part_id)->'decided_by' from part where source = 'match' and p_source = 'match' and record_key = p_key and part_id not in (select part_id from set_aside)) was) x $$;
create policy not_your_own on part as restrictive for insert with check (source not in ('credentials', 'staff', 'match') or (select (me()).kind) = 'part of FAITH' or not about_me(source, record_key, body));
-- What somebody still has: visits ahead, offers, jobs, nights on call, and private cases. Whoever keeps people sees how many. Who it's about shows only to someone whose job opens that record
create function still_has(p_person text) returns table(kind text, key text, day text, at text, branch text, patient text, what text) language sql stable security definer set search_path = public as $$
  with n as (select now_at t, to_char(now_at, 'YYYY-MM-DD') d from agency_clock), me_ as (select * from me() where role in (select role from access_rule where source = 'staff') or role = 'Information systems lead'),
    r as (select source, record_key, max(patient_id) pid, max(branch) br, merged(body order by known_at, part_id) b from part where source in ('visits', 'visit-offer', 'promise', 'on-call', 'complaints', 'incidents', 'emergency') and record_key in (select record_key from part p where source in ('visits', 'visit-offer', 'promise', 'on-call', 'complaints', 'incidents', 'emergency')
        and p_person in (body->>'staff_id', body->>'to', body->'has_it'->>'person', body->>'nurse', body->>'backup', body->>'manager', body->>'owner', body->'has_her'->>'person')) and known_at <= (select t from n) and batch_id <> all ((select not_live())::bigint[]) and part_id not in (select part_id from set_aside) group by 1, 2),
    l as (select 'visit' as kind, source, record_key, pid, br, b->>'date' as day, b->>'planned_start' as at, b->>'visit_type' as what from r, n where source = 'visits' and b->>'staff_id' = p_person and b->>'status' = 'scheduled' and b->>'date' >= d
      union all select 'offer', source, record_key, pid, br, b->>'day', b->>'start', b->>'visit_type' from r, n where source = 'visit-offer' and b->>'to' = p_person and b->>'state' = 'offered' and b->>'expires' > to_char(t, 'YYYY-MM-DD"T"HH24:MI')
      union all select 'job', source, record_key, pid, br, left(b->'due'->>'by', 10), b->'due'->>'by', case when hushed(record_key) and not handles_complaints() then null else b->>'what' end from r where source = 'promise' and b->'has_it'->>'person' = p_person and b->>'state' in ('open', 'accepted', 'doing', 'reopened')
      union all select 'night', source, record_key, null, b->>'branch', b->>'date', null, case p_person when b->>'nurse' then 'Nurse on call' when b->>'backup' then 'Backup' else 'Manager on call' end from r, n where source = 'on-call' and p_person in (b->>'nurse', b->>'backup', b->>'manager') and b->>'date' >= d
      union all select 'emergency', source, record_key, pid, br, left(b->'recognized_at'->>'came', 10), b->'recognized_at'->>'came', null from r where source = 'emergency' and b->'has_her'->>'person' = p_person and b->'ended' is null
      union all select 'private case', source, record_key, pid, br, b->>'opened', null, null from r where source in ('complaints', 'incidents') and b->>'owner' = p_person and coalesce(b->>'closed', '') = '')
  select l.kind, case when o.y then l.record_key end, l.day, l.at, l.br, case when o.y then l.pid end, case when o.y or l.kind = 'night' then l.what end from l, me_ m, lateral (select exists (select 1 from access_rule a where a.role = m.role and a.source = l.source and (a.scope = 'all' or a.scope = 'branch' and l.br = m.branch)) y) o $$;
create index on part ((body->'has_it'->>'person')) where source = 'promise';
-- What one person could do with one kind of record about one patient, by the same rules the policies on part go by. It says what the rule is and never what's on file
create function would(p_person text, p_source text, p_patient text, p_adds boolean) returns text language sql stable security definer set search_path = public as $$
  select case when outsider() or (me()).person_id is null or p_patient is not null and not exists (select 1 from access_rule where role = (me()).role and source = 'patients' and scope = 'all') then 'no' when not p.active or p.first_until is not null then 'off' when r.scope is null then 'no rule' when p_patient is null then r.scope when r.scope = 'all' then 'all'
    when r.scope = 'branch' then case when exists (select 1 from part where source = 'patients' and patient_id = p_patient and branch = p.branch) then 'branch' else 'other branch' end
    else case when exists (select 1 from care_team t where t.staff_id = p.person_id and t.patient_id = p_patient and t.from_at <= (select now_at from agency_clock)) then 'mine' else 'not theirs' end end
  from person p left join lateral (select scope from access_rule where role = p.role and source = p_source and not p_adds union all select scope from write_rule where role = p.role and source = p_source and p_adds) r on true where p.person_id = p_person and p.kind = 'person' $$;
-- Which job reviews each step of setting the agency up (AC06). A step is looked at by that job and nobody else
create function reviews(p_key text) returns text language sql immutable as $$ select case p_key when 'setup:1' then 'Administrator' when 'setup:2' then 'Privacy officer' when 'setup:3' then 'Information systems lead' when 'setup:4' then 'Director of nursing' when 'setup:5' then 'Quality lead' when 'setup:6' then 'Compliance lead' end $$;
create policy right_reviewer on part as restrictive for insert with check (source <> 'looked-at' or reviews(record_key) is null or reviews(record_key) = (select (me()).role));
-- Counts about where things come from (AD03, IN07, AC06). They're for whoever looks after the connections, who may read no patient's record: numbers go to them, and a patient's number only to somebody whose job reads patients
create function came(p_source text) returns setof part language sql stable security definer set search_path = public as $$
  select p.* from part p, agency_clock n where p.source = p_source and p.known_at <= n.now_at and p.batch_id <> all ((select not_live())::bigint[]) and p.part_id not in (select part_id from set_aside)
    and (n.chart_stopped is null or p.known_at <= n.chart_stopped or p.source <> all(from_chart()) or p.batch_id not in (select batch_id from batch where added_by = 'FAITH-LOADER')) $$;
create function keeps_pipes() returns boolean language sql stable security definer set search_path = public as $$ select exists (select 1 from access_rule where role = (me()).role and source = 'connection') $$;
-- When each kind of record last came in from outside, how many there are, and the longest it was quiet over the four weeks before that
create function pipes() returns table(source text, n bigint, last_at timestamp, quiet interval) language sql stable security definer set search_path = public as $$
  with a as (select p.source, p.record_key, p.known_at from part p, agency_clock n where keeps_pipes() and p.batch_id in (select batch_id from batch where added_by = 'FAITH-LOADER') and p.batch_id <> all ((select not_live())::bigint[]) and p.known_at <= n.now_at and p.known_at > '2001-01-01' and p.part_id not in (select part_id from set_aside)
      and (n.chart_stopped is null or p.known_at <= n.chart_stopped or p.source <> all(from_chart()))), z as (select a.source, count(distinct record_key) n, max(known_at) last_at from a group by 1),
    d as (select a.source, a.known_at - lag(a.known_at) over (partition by a.source order by a.known_at) gap from a join z using (source) where a.known_at > z.last_at - interval '28 days')
  select z.source, z.n, z.last_at, (select max(gap) from d where d.source = z.source) from z $$;
-- Everybody any other record names, beside the patient list. The two come from different places, so one can be short without the other
create function census(p_branch text) returns table(expected bigint, matched bigint, missing jsonb) language sql stable security definer set search_path = public as $$
  with r as (select x.patient_id p, x.source s, x.branch b from unnest('{referrals,faxes,eligibility-checks,claims,phone-number-checks,admission-notices,promises}'::text[]) y, lateral came(y) x where keeps_pipes() and x.patient_id is not null),
    named as (select p, array_agg(distinct s order by s) by_, max(b) b from r group by 1), list as (select distinct patient_id p from came('patients')), l as (select n.*, exists (select 1 from list where list.p = n.p) y from named n where p_branch is null or n.b = p_branch)
  select count(*), count(*) filter (where y), coalesce(jsonb_agg(jsonb_build_object('by', by_, 'branch', b, 'patient', case when exists (select 1 from access_rule where role = (me()).role and source = 'patients') then p end) order by b, p) filter (where not y), '[]') from l $$;
-- What one place says should be here, beside what is. A place that gives no total isn't in this list, and the page says so
create function tie(p_branch text) returns table(what text, part text, expected bigint, arrived bigint, since date, until date) language sql stable security definer set search_path = public as $$
  with n as (select now_at t from agency_clock where keeps_pipes()), pay as (select p.body->>'staff_id' s, (p.body->>'week_of')::date w, (p.body->>'visits')::int x from came('payroll-weeks') p where keeps_pipes()), wk as (select max(w) w from pay),
    v as (select p.record_key k, max(p.patient_id) pid, max(p.branch) b, merged(p.body order by p.known_at, p.part_id) o from came('visits') p where keeps_pipes() group by 1), done as (select v.*, (o->>'date')::date d from v where o->>'status' = 'done'),
    a as (select s, sum(x) x from pay, wk where pay.w = wk.w group by 1), c as (select o->>'staff_id' s, count(*) x from done, wk where d >= wk.w and d < wk.w + 7 group by 1),
    l as (select k, pid, b, d, o from done, n where d > (n.t::date - 14) and (p_branch is null or b = p_branch)), docs as (select distinct record_key k from came('documents')), evv as (select distinct body->>'visit_id' k from came('electronic-visit-verification')), pt as (select patient_id p, merged(body order by known_at, part_id) o from came('patients') group by 1),
    medicaid as (select l.* from l join pt on pt.p = l.pid where pt.o->>'payer_id' in (select record_key from part where source = 'payers' and body->>'kind' = 'Medicaid'))
  select 'visits', r.role, coalesce(sum(a.x), 0)::bigint, coalesce(sum(c.x), 0)::bigint, min(wk.w), min(wk.w) + 6 from wk, a full join c using (s) join person r on r.person_id = s where p_branch is null or r.branch = p_branch group by 2
  union all select 'notes', null, count(*), count(*) filter (where o->>'note_id' in (select k from docs)), min(d), max(d) from l having count(*) > 0
  union all select 'state', null, count(*), count(*) filter (where k in (select k from evv)), min(d), max(d) from medicaid having count(*) > 0
  union all select 'nights', null, 7 * count(distinct b.body->>'branch'), (select count(distinct (body->>'branch', body->>'date')) from came('on-call') q, n where (body->>'date')::date between n.t::date - 6 and n.t::date and (p_branch is null or body->>'branch' = p_branch)), min(n.t)::date - 6, min(n.t)::date from came('branches') b, n where p_branch is null or b.body->>'branch' = p_branch having count(*) > 0
  union all select 'faxes', null, sum(jsonb_array_length(f.body->'documents')), count(*) filter (where false) + sum((select count(*) from jsonb_array_elements_text(f.body->'documents') x where x in (select k from docs))), min((f.body->>'at')::date), max((f.body->>'at')::date) from came('faxes') f, n where (f.body->>'at')::date > n.t::date - 14 and jsonb_typeof(f.body->'documents') = 'array' and (p_branch is null or f.branch = p_branch) having count(*) > 0 $$;
-- What FAITH handed to somebody outside, without the words. sent: when it went. taken: when they took it. reached: when they said it landed. Its own number is a stand-in for the real one, which holds a patient's number
create function sent_out() returns table(id text, service text, kind text, branch text, sent text, taken text, reached text, receipt text, never text, key text, patient text) language sql stable security definer set search_path = public as $$
  with m as (select r.role from me() r where keeps_pipes()), e as (select body->>'thread' k, max(case body->>'stage' when 'never arrived' then coalesce(body->'proof'->>'why', 'It never got there') end) never from came('communication-event') where exists (select 1 from m) group by 1),
    c as (select p.record_key k, max(p.patient_id) pid, max(p.branch) b, merged(p.body order by p.known_at, p.part_id) o from came('conversation') p where exists (select 1 from m) group by 1),
    l as (select c.k, coalesce(x.service, c.o->'about'->>'company', 'Nobody answered') s, 'conversation' src, case c.o->'about'->>'way' when 'voice' then 'A call' else 'A text' end kind, b, c.o->>'sent_at' sent, to_char(x.at_clock, 'YYYY-MM-DD"T"HH24:MI') taken, c.o->>'reached_phone_at' reached, x.body->>'receipt' receipt, e.never, pid from c left join e on e.k = c.k left join outside x on x.key = c.k and x.service like '%(made up)' where c.o->'about'->>'direction' = 'Out' and c.o->>'sent_at' is not null
      union all select o.key, o.service, 'patients', null, (select max(p.branch) from part p where p.patient_id = substring(o.key from 'MU-[0-9]+|PT-[0-9A-Za-z]+')), to_char(o.at_clock, 'YYYY-MM-DD"T"HH24:MI'), to_char(o.at_clock, 'YYYY-MM-DD"T"HH24:MI'), to_char(o.at_clock, 'YYYY-MM-DD"T"HH24:MI'), o.body->>'receipt', null, substring(o.key from 'MU-[0-9]+|PT-[0-9A-Za-z]+') from outside o where o.service not like '%(made up)' and exists (select 1 from m))
  select 'N-' || left(md5(l.s || l.k), 10), l.s, l.kind, l.b, l.sent, l.taken, l.reached, l.receipt, l.never, case when o.y then l.k end, case when o.y then l.pid end from l, lateral (select exists (select 1 from access_rule a, m where a.role = m.role and a.source = l.src) y) o $$;
-- Who has the patient line in office hours, and who's told when nobody on call answers (AD01). One answer for everybody who asks, whatever they may read
create function chain(p_branch text) returns jsonb language sql stable security definer set search_path = public as $$
  select merged(body order by known_at, part_id) from part where source = 'agency-setting' and record_key = 'chain:' || p_branch and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside) and not outsider() $$;
-- A step of the agency's own in intake is a line in the rule library (HH-728). It comes in only through add_step, with a batch behind it, so the page for one person to add
-- a version of a rule can't make one. A version keeps the moment it was added and the referrals that were already here, and those stay on the version they started with.
alter table library drop constraint library_kind_check, add constraint library_kind_check check (kind in ('limit','visit type','skilled need','chart section','payer rule','intake step'));
create function own_step_only() returns trigger language plpgsql security definer set search_path = public as $$ begin
  if not exists (select 1 from addition where batch_id = new.batch_id and kind = 'intake-step') then raise exception 'A step in intake goes through Workflows, where a second person says yes'; end if; return new; end $$;
create trigger own_step before insert on library for each row when (new.kind = 'intake step') execute function own_step_only();
create function add_step(p_batch bigint, p_step jsonb, p_starts date, p_why text) returns void language plpgsql security definer set search_path = public as $$
declare who person := me(); last library; t timestamp; s jsonb := jsonb_strip_nulls(p_step); d jsonb; had jsonb; begin
  perform pg_advisory_xact_lock(728); select now_at into t from agency_clock;
  if '' in (coalesce(trim(s->>'step'), ''), coalesce(trim(s->>'name'), ''), coalesce(trim(s->>'asks'), ''), coalesce(trim(s->>'closes'), ''), coalesce(trim(s->>'source'), '')) then raise exception 'A step needs a name, what to do, what closes it and where it comes from'; end if;
  if p_starts is null or p_starts < t::date then raise exception 'A step can''t start before today. The cases that are running keep what they have'; end if;
  if s->>'owner' = s->>'backup' or (select count(distinct role) from write_rule where source = 'step-work' and role <> 'Founder' and role in (s->>'owner', s->>'backup')) <> 2 then raise exception '% needs a job that has it and another job behind it, and both have to work the referral desk', s->>'name'; end if;
  if coalesce(s->>'holds', '') not in ('nothing','registration','claim') then raise exception 'Say what % holds', s->>'name'; end if;
  if coalesce(s->>'unit', '') not in ('hours','days','business days') or coalesce(s->>'amount', '') !~ '^(0|[1-9][0-9]{0,2})$' or s->>'amount' = '0' and s->>'unit' <> 'days' or coalesce(s->>'start', '') not in ('referral','yes') then raise exception 'Say how long there is for %', s->>'name'; end if;
  select * into last from library where kind = 'intake step' and item_id = s->>'step' and library_id not in (select library_id from library_aside) order by starts_on desc, version desc limit 1;
  if last.starts_on > p_starts then raise exception 'Version % of % starts on %. The new one can''t start before that', last.version, last.name, to_char(last.starts_on, 'FMMon FMDD, YYYY'); end if;
  if last.library_id is null and exists (select 1 from library where kind = 'intake step' and lower(name) = lower(trim(s->>'name')) and library_id not in (select library_id from library_aside)) then raise exception 'There''s already a step called %', trim(s->>'name'); end if;
  if last.library_id is not null then update library set ends_on = greatest(p_starts - 1, last.starts_on) where library_id = last.library_id and coalesce(ends_on, 'infinity') > greatest(p_starts - 1, last.starts_on); end if;
  select coalesce(jsonb_agg(distinct record_key), '[]') into had from part where p_starts = t::date and source = 'referrals' and known_at <= t and (body->>'received_at' >= to_char(t, 'YYYY-MM-DD"T"HH24:MI') or body->>'received_at' = to_char(t, 'YYYY-MM-DD'));
  d := (s - array['step','name','asks','source','words','why']) || jsonb_build_object('since', to_char(t, 'YYYY-MM-DD"T"HH24:MI'), 'already', had);
  insert into library(kind, item_id, version, name, says, data, starts_on, source, exact_words, read_on, read_by, added_by, why, batch_id, cut_id, cut_ends)
    select 'intake step', s->>'step', (select coalesce(max(version), 0) + 1 from library where kind = 'intake step' and item_id = s->>'step'), trim(s->>'name'), trim(s->>'asks'), d, p_starts, trim(s->>'source'), nullif(trim(s->>'words'), ''), t::date, 'Read by ' || who.name, who.person_id, coalesce(nullif(trim(p_why), ''), 'New here'), p_batch, last.library_id, last.ends_on; end $$;
create function step_batch(p_name text, p_how text, p_steps int) returns bigint language plpgsql security definer set search_path = public as $$ declare who person := me(); b bigint; begin
  insert into batch(name, added_by, typed_by, records, parts) values (left(p_name, 200), who.person_id, coalesce(nullif(current_setting('faith.typed_by', true), ''), who.person_id), p_steps, 1) returning batch_id into b;
  insert into addition(batch_id, kind, how, lines, clock_at) select b, 'intake-step', p_how, p_steps, now_at from agency_clock; return b; end $$;
-- Cody's own way in on the practice agency, one step at a time. Everybody else drafts it in Workflows and a second person says yes.
create function add_own_step(p_step jsonb, p_starts date, p_why text) returns bigint language plpgsql security definer set search_path = public as $$ declare b bigint; begin
  if (me()).role is distinct from 'Founder' then raise exception 'Only the founder puts a step straight in. Draft it in Workflows, and a second person says yes'; end if;
  b := step_batch('A step in intake: ' || coalesce(p_step->>'name', ''), 'typed', 1); perform add_step(b, p_step, p_starts, p_why); return b; end $$;
-- Whose hands a step is in: the job that has it or the one behind it, by the version its referral started with.
create function step_is_mine(b jsonb) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from library l, me() m where l.kind = 'intake step' and l.item_id = b->>'step' and l.version::text = b->>'version' and l.library_id not in (select library_id from library_aside) and (m.role = 'Founder' or m.role in (l.data->>'owner', l.data->>'backup'))) $$;
create policy my_step on part as restrictive for insert with check (source <> 'step-work' or step_is_mine(body));
-- Workflows. What a source says reaches a draft only while somebody's permission stands. A run and a yes are never written over. Whoever wrote any part of a draft can't say yes to it,
-- and a yes is for that draft as it was run: the mark is made of its steps and of the rules under it, so one change to either and it counts for nothing.
create function source_open(k text) returns boolean language sql stable security definer set search_path = public as $$
  select k is null or coalesce((select merged(body order by known_at, part_id)->>'permission' from part where source = 'workflow-source' and record_key = split_part(k, ':', 1) and not outsider()), '') = 'given' $$;
create function workflow_open(p_draft text) returns boolean language sql stable security definer set search_path = public as $$
  select coalesce((select merged(body order by known_at, part_id)->>'state' from part where source = 'workflow-draft' and record_key = p_draft and part_id not in (select part_id from set_aside) and not outsider()), '') = 'open' $$;
create function workflow_mark(p_draft text) returns text language sql stable security definer set search_path = public as $$
  with mine as (select source, record_key, merged(body order by known_at, part_id) b from part where source in ('workflow-step', 'workflow-draft') and (record_key = p_draft or starts_with(record_key, p_draft || ':')) and part_id not in (select part_id from set_aside) and not outsider() group by 1, 2)
  select md5((select coalesce(string_agg(record_key || jsonb_strip_nulls(b)::text, '|' order by record_key collate "C"), '') from mine where source = 'workflow-step')
    || (select coalesce(string_agg(x.k || ' ' || l.version || coalesce(' ' || l.library_id, ''), '|' order by x.k collate "C"), '') from mine, jsonb_object_keys(case jsonb_typeof(b->'base') when 'object' then b->'base' else '{}' end) x(k) cross join agency_clock z
      left join lateral (select version, library_id from library where kind = 'limit' and item_id = x.k and library_id not in (select library_id from library_aside) and coalesce(starts_on, '-infinity') <= z.now_at::date and coalesce(ends_on, 'infinity') >= z.now_at::date order by starts_on desc nulls last, version desc limit 1) l on true where source = 'workflow-draft')
    || (select coalesce(string_agg(library_id::text, ' ' order by library_id), '') from library where kind = 'intake step' and library_id not in (select library_id from library_aside))) $$;
create function workflow_authors(p_draft text) returns text[] language sql stable security definer set search_path = public as $$
  select coalesce(array_agg(distinct x), '{}') from part p join batch b using (batch_id) cross join lateral unnest(array[b.added_by, b.typed_by]) x where p.source in ('workflow-step', 'workflow-draft', 'workflow-clash') and (p.record_key = p_draft or starts_with(p.record_key, p_draft || ':')) and not outsider() $$;
create function may_say_yes(b jsonb) returns boolean language sql stable security definer set search_path = public as $$
  select workflow_open(b->>'draft') and not array[(me()).person_id, typing()] && workflow_authors(b->>'draft') and b->>'mark' = workflow_mark(b->>'draft')
    and exists (select 1 from part r where r.source = 'workflow-run' and r.record_key = b->>'run' and r.body->>'draft' = b->>'draft' and r.body->>'mark' = b->>'mark' and r.body->>'result' = 'passed' and (r.body->>'whole')::boolean) $$;
create function said_once(s text, k text) returns boolean language sql stable security definer set search_path = public as $$ select not exists (select 1 from part where source = s and record_key = k) $$;
create policy workflow_rules on part as restrictive for insert with check (case source
  when 'workflow-words' then source_open(record_key) when 'workflow-piece' then source_open(record_key)
  when 'workflow-step' then source_open(body->>'piece') and workflow_open(split_part(record_key, ':', 1)) when 'workflow-clash' then workflow_open(split_part(record_key, ':', 1))
  when 'workflow-run' then said_once(source, record_key) and body->>'mark' = workflow_mark(body->>'draft') when 'workflow-yes' then said_once(source, record_key) and may_say_yes(body) else true end);
-- Permission taken back. What was read from it, what somebody made of it and every step in an open draft that came from it stop counting. Nothing is deleted.
create function take_back_source(p_source text, p_why text) returns int language plpgsql security definer set search_path = public as $$ declare who person := me(); t timestamp; n int; begin
  if not exists (select 1 from write_rule where role = who.role and source = 'workflow-source') or not source_open(p_source) then raise exception 'There''s no permission here to take back'; end if;
  if coalesce(trim(p_why), '') = '' then raise exception 'Say why it''s being taken back'; end if;
  select now_at into t from agency_clock;
  insert into set_aside select p.part_id, 'source ' || p_source || ' taken back', t, who.person_id from part p where p.part_id not in (select part_id from set_aside) and (p.source in ('workflow-words', 'workflow-piece') and starts_with(p.record_key, p_source || ':')
    or p.source in ('workflow-step', 'workflow-clash') and workflow_open(split_part(p.record_key, ':', 1)) and exists (select 1 from part q where q.source = 'workflow-step' and starts_with(q.body->>'piece', p_source || ':') and split_part(q.record_key, ':', 1) = split_part(p.record_key, ':', 1) and split_part(q.record_key, ':', 2) = split_part(p.record_key, ':', 2))) on conflict do nothing;
  get diagnostics n = row_count; return n; end $$;
create function publish_steps(p_draft text, p_starts date, p_before jsonb) returns bigint language plpgsql security definer set search_path = public as $$ declare who person := me(); b bigint; r record; was library; n int := 0; m text := workflow_mark(p_draft); begin
  if not exists (select 1 from write_rule where role = who.role and source = 'workflow-yes') then raise exception 'Only the founder, an administrator or the compliance lead puts a workflow in place'; end if;
  perform pg_advisory_xact_lock(728);
  if not workflow_open(p_draft) then raise exception 'That draft isn''t open'; end if;
  if not exists (select 1 from part y join batch o using (batch_id) where y.source = 'workflow-yes' and y.body->>'draft' = p_draft and y.body->>'mark' = m and not array[o.added_by, o.typed_by] && workflow_authors(p_draft)) then raise exception 'Nobody has said yes to this draft as it is now. Run the cases again, and somebody who didn''t write it says yes'; end if;
  if exists (select 1 from (select merged(body order by known_at, part_id) b from part where source = 'workflow-clash' and starts_with(record_key, p_draft || ':') and part_id not in (select part_id from set_aside) group by record_key) x where x.b->>'chosen' is null) then raise exception 'Two people changed the same step, and nobody has chosen yet'; end if;
  b := step_batch('A new version of our steps in intake', 'typed', 1);
  for r in select merged(p.body order by p.known_at, p.part_id) s from part p where p.source = 'workflow-step' and starts_with(p.record_key, p_draft || ':') and p.part_id not in (select part_id from set_aside) group by p.record_key order by p.record_key loop
    select * into was from library where kind = 'intake step' and item_id = r.s->>'step' and library_id not in (select library_id from library_aside) order by starts_on desc, version desc limit 1;
    if was.library_id is null and coalesce((r.s->>'out')::boolean, false) or was.library_id is not null and was.name = r.s->>'name' and was.says = r.s->>'asks' and was.source = r.s->>'source' and coalesce(was.exact_words, '') = coalesce(r.s->>'words', '') and was.data - array['since','already'] = jsonb_strip_nulls(r.s) - array['step','name','asks','source','words','why'] then continue; end if;
    perform add_step(b, r.s, p_starts, coalesce(nullif(trim(r.s->>'why'), ''), 'Draft ' || p_draft)); n := n + 1; end loop;
  if n = 0 then raise exception 'This draft is the same as what''s in place, so there''s nothing to put in place'; end if;
  update addition set lines = n, before = p_before where batch_id = b;
  insert into part(source, record_key, known_at, body, batch_id) select 'workflow-draft', p_draft, now_at, jsonb_build_object('state', 'published', 'published_at', to_char(now_at, 'YYYY-MM-DD"T"HH24:MI'), 'starts', p_starts, 'batch', b, 'published_by', who.name), b from agency_clock; return b; end $$;
-- When a batch with a step in it comes out, what somebody did for that step on a referral goes with it.
create or replace function goes_with(p_batch bigint) returns setof part language sql stable security definer set search_path = public as $$
  with born as materialized (select * from born_in(p_batch)), step as materialized (select item_id, version::text v from library where batch_id = p_batch and kind = 'intake step'), seen as materialized (select b.record_key k, (select max(patient_id) from part where source = 'visits' and record_key = b.record_key) pid from born b where b.source = 'visits')
  select p.* from part p where (select (me()).role) in ('Founder', 'Administrator') and p.part_id not in (select part_id from set_aside)
    and (p.batch_id = p_batch or (p.source, p.record_key) in (select source, record_key from born) or p.patient_id in (select record_key from born where source = 'patients') or p.source = 'step-work' and (p.body->>'step', p.body->>'version') in (select item_id, v from step)
      or p.patient_id in (select pid from seen) and (p.body->>'visit_id' in (select k from seen) or p.body->>'visit' in (select k from seen))) $$;
-- The same as numbers, for the page. A kind this person's job can't open is left out, because even a count would say that somebody has a private case.
create function goes_count(p_batch bigint) returns table(source text, n bigint, more bigint) language sql stable security definer set search_path = public as $$
  select source, count(distinct record_key), count(distinct record_key) filter (where batch_id <> p_batch) from goes_with(p_batch) where source in (select source from access_rule where role = (me()).role) group by 1 order by 1 $$;
"""

def grants(app):
    return f"""
revoke all on all tables in schema public from public; revoke execute on all functions in schema public from public;
grant usage on schema public to {app};
grant select on all tables in schema public to {app};
grant insert on log, part, batch to {app}; grant insert, update, delete on worked_out to {app}; grant update on worked_state to {app}; grant insert, update, delete on session to {app}; grant insert, update on preference to {app};
grant insert, update on device_sent, passkey, family_try to {app}; grant insert, update, delete on family_session to {app};
grant execute on function license_for(text), typing(), on_file(text), opens_case(text,text), goes_count(bigint), may_give(text), start_person(text,text,text,text), whose_job(text), change_person(text,text,text), sign_in_off(text), sign_in_on(text), first_password(text,text), my_password(text), about_me(text,text,jsonb), still_has(text), would(text,text,text,boolean), chain(text), from_chart(), reviews(text), keeps_pipes(), pipes(), census(text), tie(text), sent_out(), me(), my_file(), outsider(), my_patient(), only_these(jsonb,text[]), family(text,text), writes_for(text,text), invite_family(text,text,text), end_family(text), office(text), keeps_office(text), invite_office(text,text), end_office(text), end_helpers(), owns_case(text,text), offered(text), called_me(text), my_job(text), handles_complaints(), hushed(text), said_so_far(text), order_number(text,text,text), set_practice(jsonb), save_place(text), go_to_place(bigint), my_visit(text), my_notes(), my_note(text), my_unsigned(), sign_my_note(text,text,text), make_visit(text), own_visit(text), taken_slots(text[]), take_offer(text), outside_once(text,text,jsonb), add_rule(text,text,date,text,jsonb,text,text,text,text), set_clock(timestamp), stop_chart(boolean), join_team(text,text), next_patient(), lapsed(text), ai_spend(text,text,numeric,text), ai_set_limits(numeric,numeric), merged(jsonb), jsonb_concat(jsonb,jsonb) to {app};
grant insert, update on addition to {app}; grant execute on function went_with(), may_add(), add_item(bigint,text,text,text,date,text,jsonb,text,text), add_person(text,text,text,text), add_team(bigint,text,text), next_number(text), take_out(bigint,text), not_live(), import_counts(bigint), go_live(bigint), is_leaving() to {app}; grant insert, update on leaving to {app}; grant update on import_run to {app};
grant execute on function chart_back(), chart_was_right(text,timestamp) to {app}; grant insert, update on did_once to {app};
grant execute on function add_own_step(jsonb,date,text), step_is_mine(jsonb), source_open(text), workflow_open(text), workflow_mark(text), workflow_authors(text), may_say_yes(jsonb), said_once(text,text), take_back_source(text,text), publish_steps(text,date,jsonb) to {app};
"""
