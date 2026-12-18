create table teams (
    id bigint generated always as identity primary key,
    name text not null,
    abbreviation text not null unique,
    city text not null
);

create table venues (
    id bigint generated always as identity primary key,
    name text not null,
    city text not null,
    state text,
    timezone text not null
);

create table games (
    id bigint generated always as identity primary key,
    home_team_id bigint not null references teams (id),
    away_team_id bigint not null references teams (id),
    venue_id bigint not null references venues (id),
    starts_at timestamptz not null,
    unique (home_team_id, away_team_id, starts_at),
    check (home_team_id <> away_team_id)
);

create table provider_events (
    id bigint generated always as identity primary key,
    game_id bigint not null references games (id),
    provider text not null,
    external_id text not null,
    event_url text,
    unique (provider, external_id),
    unique (game_id, provider)
);

create table price_snapshots (
    id bigint generated always as identity primary key,
    provider_event_id bigint not null references provider_events (id),
    captured_at timestamptz not null default now(),
    currency text not null default 'USD',
    lowest_price numeric(10, 2),
    average_price numeric(10, 2),
    highest_price numeric(10, 2),
    listing_count integer
);

create index price_snapshots_latest
    on price_snapshots (provider_event_id, captured_at desc);