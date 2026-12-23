create extension if not exists pgcrypto;

create table if not exists public.calculation_history (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null,
    calculation_type text not null check (calculation_type in ('buffer', 'conversion', 'media', 'growth')),
    inputs jsonb not null,
    result jsonb not null,
    created_at timestamptz not null default now()
);

create index if not exists calculation_history_owner_created_idx
    on public.calculation_history (owner_id, created_at desc);

alter table public.calculation_history enable row level security;
grant select, insert on public.calculation_history to authenticated;

drop policy if exists calculation_history_select_own on public.calculation_history;
create policy calculation_history_select_own
    on public.calculation_history for select to authenticated
    using (auth.uid() = owner_id);

drop policy if exists calculation_history_insert_own on public.calculation_history;
create policy calculation_history_insert_own
    on public.calculation_history for insert to authenticated
    with check (auth.uid() = owner_id);

-- History uses the signed-in Supabase user JWT and these owner-scoped RLS rules.
-- The service-role key is not required by the web app, API, Android APK, or CI.
