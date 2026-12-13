-- Supabase SQL Editor에서 customers 테이블 구조를 확인할 때 사용합니다.
create table if not exists public.customers (
    id text primary key,
    pwd_hash text not null,
    name text not null,
    age smallint not null check (age between 1 and 150),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

alter table public.customers enable row level security;
