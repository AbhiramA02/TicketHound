create table users (
    id bigint generated always as identity primary key,
    email text not null unique,
    password_hash text not null,
    home_airport char(3) not null,
    check (home_airport ~ '^[A-Z]{3}$')
);

create table trips (
    id bigint generated always as identity primary key,
    user_id bigint not null references users (id),
    name text not null,
    origin_iata char(3) not null,
    destination_iata char(3) not null,
    check (origin_iata ~ '^[A-Z]{3}$'),
    check (destination_iata ~ '^[A-Z]{3}$'),
    check (origin_iata <> destination_iata)
);

create table trip_options (
    id bigint generated always as identity primary key,
    trip_id bigint not null references trips (id),
    depart_on date not null,
    return_on date not null,
    unique (trip_id, depart_on, return_on),
    check (return_on >= depart_on)
);

create table fare_checks (
    id bigint generated always as identity primary key,
    trip_option_id bigint not null references trip_options (id),
    partner text not null,
    amount numeric(10, 2),
    currency char(3) not null default 'USD',
    outbound_url text,
    checked_at timestamptz not null default now(),
    nearby_amount numeric(10, 2),
    nearby_depart_on date,
    nearby_return_on date,
    nearby_origin char(3),
    nearby_destination char(3),
    nearby_url text
);

create index fare_checks_latest on fare_checks (trip_option_id, checked_at desc);
