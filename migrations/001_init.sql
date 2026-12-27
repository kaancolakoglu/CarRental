-- migrate:up
create table conversations (
    id uuid primary key default gen_random_uuid(),
    channel text not null check (channel in ('web_chat', 'whatsapp')),
    phone text,
    status text not null default 'open' check (status in ('open', 'waiting', 'with_agent')),
    created_at timestamptz not null default now()
);

create table messages (
    id bigint generated always as identity primary key,
    conversation_id uuid not null references conversations (id),
    role text not null check (role in ('customer', 'assistant')),
    text text not null,
    created_at timestamptz not null default now()
);

create table steps (
    id bigint generated always as identity primary key,
    conversation_id uuid not null references conversations (id),
    trace_id uuid not null,
    name text not null,
    ok boolean not null,
    error text,
    duration_ms integer not null,
    created_at timestamptz not null default now()
);

-- migrate:down
