-- Firangi: FRESH Supabase Auth/profile foundation, version 1.
-- Run ONCE in the SQL Editor of the correct, new Supabase project, BEFORE signup.
-- This script does not delete or import any data. It does NOT configure the
-- Android app, create passwords, create an owner, or implement backend features.
-- If any Firangi object already exists, the transaction fails and rolls back.
-- See supabase/README.md for setup, owner assignment, testing and limitations.

begin;

-- A separate, non-exposed schema holds server-managed authorization data.
-- No anonymous/authenticated/client role is granted access to it.
create schema firangi_private;
revoke all on schema firangi_private from public, anon, authenticated;

-- Supabase Auth owns credentials in auth.users. Never store passwords here.
-- Additional profile fields are optional and under each user's own control;
-- email, verification, bans, roles and permissions do not come from this table.
create table public.firangi_profiles (
    id uuid primary key references auth.users(id) on delete cascade,
    display_name text check (
        display_name is null or
        (char_length(btrim(display_name)) between 1 and 100 and display_name !~ '[[:cntrl:]]')
    ),
    age smallint check (age is null or age between 1 and 120),
    mobile text check (mobile is null or mobile ~ '^\+?[0-9]{7,15}$'),
    language_pref text not null default 'en' check (
        char_length(language_pref) <= 20 and language_pref ~ '^[a-zA-Z]{2,8}(-[a-zA-Z0-9]{1,8})*$'
    ),
    created_at timestamptz not null default now()
);

alter table public.firangi_profiles enable row level security;
revoke all on table public.firangi_profiles from public, anon, authenticated;
grant select on table public.firangi_profiles to authenticated;
-- No insert/delete, no changes to id or created_at by clients.
grant update (display_name, age, mobile, language_pref) on public.firangi_profiles to authenticated;

create policy firangi_profile_read_own on public.firangi_profiles
    for select to authenticated using ((select auth.uid()) = id);
create policy firangi_profile_update_own on public.firangi_profiles
    for update to authenticated
    using ((select auth.uid()) = id)
    with check ((select auth.uid()) = id);

-- A profile is created for new Auth users. Client-supplied metadata is not
-- copied into privilege fields or trusted as proof of identity.
create function firangi_private.create_profile_for_auth_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
    insert into public.firangi_profiles (id) values (new.id);
    return new;
end;
$$;
revoke all on function firangi_private.create_profile_for_auth_user() from public, anon, authenticated;

create trigger firangi_create_profile_after_signup
    after insert on auth.users
    for each row execute function firangi_private.create_profile_for_auth_user();

-- Owner is never granted by email, user metadata, a signup trigger, or an app
-- request. Initially empty. SQL Editor administrator must later insert the
-- independently verified Auth user's UUID; see README. This is only a private
-- record, not an implemented owner authorization guard or dashboard.
create table firangi_private.owner_account (
    singleton boolean primary key default true check (singleton),
    user_id uuid not null unique references auth.users(id) on delete restrict,
    assigned_at timestamptz not null default now()
);
alter table firangi_private.owner_account enable row level security;
revoke all on table firangi_private.owner_account from public, anon, authenticated;

commit;
