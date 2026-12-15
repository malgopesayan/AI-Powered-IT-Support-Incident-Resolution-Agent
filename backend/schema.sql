-- Run in Supabase SQL editor before enabling hosted mode.
create extension if not exists vector with schema extensions;
create table if not exists public.resolve_tickets (
 id varchar(36) primary key, owner varchar(128) not null,
 version integer not null default 1, payload json not null
);
create index if not exists ix_resolve_tickets_owner on public.resolve_tickets(owner);
create table if not exists public.resolve_knowledge (
 id varchar(64) primary key, title varchar(200) not null, content text not null,
 status varchar(20) not null, embedding_model varchar(200),
 embedding extensions.vector(768)
);
alter table public.resolve_tickets enable row level security;
alter table public.resolve_knowledge enable row level security;
revoke all on public.resolve_tickets, public.resolve_knowledge from anon, authenticated;
-- Use private server-side DB credentials. Prefer a dedicated restricted DB role.
