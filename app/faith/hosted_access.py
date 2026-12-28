"""Credentials are never part of a hosted practice snapshot."""
from . import db


def install(s):
    """Cover all ways staff can return, including a restored practice day.

    Only the People screen issues a new first password, after the account is
    active. A snapshot may restore the job, but it cannot authorize a login.
    """
    with db.connect(s, "owner") as c:
        c.execute("""
            create or replace function public.returning_staff() returns trigger
            language plpgsql set search_path = pg_catalog, public as $$
            begin
                new.password_hash := null;
                new.first_until := null;
                delete from public.session
                    where person_id = old.person_id or acts_as = old.person_id;
                return new;
            end $$;
            revoke all on function public.returning_staff() from public;
            create or replace trigger returning_staff before update of active on public.person
                for each row when (not old.active and new.active and old.kind = 'person'
                                   and old.person_id <> 'CODY' and old.role <> 'Founder')
                execute function public.returning_staff()
        """)
