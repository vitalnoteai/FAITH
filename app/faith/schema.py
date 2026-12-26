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
    sql = []
    for rec, fields in contracts().items():
        t = table(rec)
        cols = ["row_id bigint generated always as identity primary key", "known_at timestamp not null"] + [f'"{f["field"]}" {kind(f["form_or_allowed_values"])}' for f in fields]
        sql.append(f"create table {t} ({', '.join(cols)});")
        for f in fields:
            note = f"{f['field_id']}. {f['what_it_holds']}. Needed: {f['when_its_required']}".replace("'", "''")
            sql.append(f"comment on column {t}.\"{f['field']}\" is '{note}';")
        sql.append(f"alter table {t} enable row level security; create policy seen on {t} for select using (known_at <= (select now_at from agency_clock));")
    return "\n".join(sql)

BASE = r"""
create table person (person_id text primary key, name text not null, role text not null, branch text, kind text not null check (kind in ('person','part of FAITH')),
  login text unique, password_hash text, active boolean not null default true);
create table session (token_hash text primary key, person_id text not null references person, acts_as text references person, csrf text not null, started timestamptz not null default now(), ends timestamptz not null);
create table agency_clock (only_one boolean primary key default true check (only_one), now_at timestamp not null);
create table batch (batch_id bigint generated always as identity primary key, name text not null, added_by text not null references person, added_at timestamptz not null default now(), records int not null default 0, parts int not null default 0);
create table part (part_id bigint generated always as identity primary key, source text not null, record_key text not null, patient_id text, branch text, known_at timestamp not null, body jsonb not null, batch_id bigint not null references batch);
create index on part (source, record_key); create index on part (patient_id, source); create index on part (known_at); create index on part ((body->>'date')) where source = 'visits';
create table care_team (staff_id text not null, patient_id text not null, from_at timestamp not null, primary key (staff_id, patient_id));
create table access_rule (role text not null, source text not null, scope text not null check (scope in ('all','branch','mine')), primary key (role, source));
create table log (log_id bigint generated always as identity primary key, at timestamptz not null default now(), clock_at timestamp, person_id text not null, acts_as text, did text not null check (did in ('read','changed','refused','signed in','signed out','AI call')), what text not null, patient_id text, detail jsonb);
create index on log (at);
create table ai_limit (only_one boolean primary key default true check (only_one), tell_at numeric not null, stop_at numeric not null);
create table ai_use (use_id bigint generated always as identity primary key, at timestamptz not null default now(), month text not null, what_for text not null, model text not null, cost numeric not null check (cost >= 0), result text not null);
create table notice (notice_id bigint generated always as identity primary key, at timestamptz not null default now(), to_whom text not null, words text not null, once_key text unique);

create function no_rewrite() returns trigger language plpgsql as $$ begin raise exception 'This record only grows. Nothing in it is changed or removed'; end $$;
create trigger keep_log before update or delete on log for each row execute function no_rewrite();
create trigger keep_part before update on part for each row execute function no_rewrite();

create aggregate merged(jsonb) (sfunc = jsonb_concat, stype = jsonb, initcond = '{}');
create function me() returns person language sql stable security definer set search_path = public as $$ select p from person p where person_id = current_setting('faith.person', true) and active $$;

alter table part enable row level security;
create policy seen on part for select using (
  known_at <= (select now_at from agency_clock)
  and exists (select 1 from access_rule a where a.role = (select (me()).role) and a.source = part.source and (a.scope = 'all'
    or (a.scope = 'branch' and part.branch = (select (me()).branch))
    or (a.scope = 'mine' and part.patient_id in (select t.patient_id from care_team t where t.staff_id = (select (me()).person_id) and t.from_at <= (select now_at from agency_clock))))));
create policy added on part for insert with check (known_at = (select now_at from agency_clock));

create view record with (security_invoker = true) as
  select source, record_key, max(patient_id) patient_id, max(branch) branch, min(known_at) first_known, max(known_at) last_known, merged(body order by known_at, part_id) body
  from part group by source, record_key;

create function set_clock(t timestamp) returns void language plpgsql security definer set search_path = public as $$
begin if (me()).role is distinct from 'Founder' then raise exception 'Only the founder moves the clock'; end if; update agency_clock set now_at = t; end $$;
create function ai_spend(p_what text, p_model text, p_cost numeric, p_month text) returns text language plpgsql security definer set search_path = public as $$
declare l ai_limit; used numeric; begin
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
grant insert on log, part, batch to {app}; grant insert, update, delete on session to {app};
grant execute on function me(), set_clock(timestamp), ai_spend(text,text,numeric,text), ai_set_limits(numeric,numeric), merged(jsonb), jsonb_concat(jsonb,jsonb) to {app};
"""
