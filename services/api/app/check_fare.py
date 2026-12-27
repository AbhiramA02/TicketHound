#Connects PostgreSQL DB to External Flight Pricing API and retrieves cheapest flight prices.
import os
from pathlib import Path 

import httpx
import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

#Loads environment variables from .env file
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

AVIASALES = "https://www.aviasales.com"

#Retrieves cheapest flight prices from TravelPayouts API.
def fetch_cheapest(origin: str, destination: str, depart_on, return_on) -> dict | None:
    #Constructs API request URL with required parameters.
    response = httpx.get(
        "https://api.travelpayouts.com/aviasales/v3/prices_for_dates",
        headers={"X-Access-Token": os.environ["TRAVELPAYOUTS_TOKEN"]},
        params={
            "origin": origin,
            "destination": destination,
            "departure_at": depart_on.isoformat(),
            "return_at": return_on.isoformat(),
            "one_way": "false",
            "sorting": "price",
            "limit": 1,
            "currency": "USD",
            "market": "us",
        },
        timeout=30,
    )
    response.raise_for_status()
    body = response.json()
    if not body.get("success"):
        raise RuntimeError(body.get("error") or "Travelpayouts request failed")
    data = body.get("data") or []
    return data[0] if data else None

def travelpayouts_get(path: str, params: dict) -> dict:
    response = httpx.get(
        f"https://api.travelpayouts.com{path}",
        headers={"X-Access-Token": os.environ["TRAVELPAYOUTS_TOKEN"]},
        params=params,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()

def iso_date(value: str | None) -> str | None:
    if not value:
        return None
    return value[:10]

def day_month(iso_date: str) -> str:
    date = iso_date[:10]
    return f"{date[8:10]}{date[5:7]}"

def search_url(origin: str, destination: str, depart_on: str, return_on: str) -> str:
    return (
        "https://www.aviasales.com/search/"
        f"{origin}{day_month(depart_on)}{destination}{day_month(return_on)}1"
    )

def nearby_candidate(row: dict, amount_key: str) -> dict | None:
    depart_on = iso_date(row.get("depart_date") or row.get("departure_at"))
    return_on = iso_date(row.get("return_date") or row.get("return_at"))
    origin = row.get("origin_airport") or row.get("origin")
    destination = row.get("destination_airport") or row.get("destination")
    amount = row.get(amount_key)
    if not depart_on or not return_on or not origin or not destination or amount is None:
        return None
    link = row.get("link")
    return {
        "amount": amount,
        "depart_on": depart_on,
        "return_on": return_on,
        "origin": origin,
        "destination": destination,
        "url": AVIASALES + link if link else search_url(origin, destination, depart_on, return_on),
    }

def fetch_week_nearby(origin: str, destination: str, depart_on, return_on) -> list[dict]:
    body = travelpayouts_get(
        "/v2/prices/week-matrix",
        {
            "origin": origin,
            "destination": destination,
            "depart_date": depart_on.isoformat(),
            "return_date": return_on.isoformat(),
            "currency": "usd",
            "market": "us",
            "show_to_affiliates": "false",
        },
    )
    if not body.get("success"):
        raise RuntimeError(body.get("error") or "Travelpayouts week lookup failed")
    rows = []
    for row in body.get("data") or []:
        candidate = nearby_candidate(row, "value")
        if candidate:
            rows.append(candidate)
    return rows

def fetch_nearest_nearby(origin: str, destination: str, depart_on, return_on) -> list[dict]:
    body = travelpayouts_get(
        "/v2/prices/nearest-places-matrix",
        {
            "origin": origin,
            "destination": destination,
            "depart_date": depart_on.isoformat()[:7],
            "return_date": return_on.isoformat()[:7],
            "flexibility": 3,
            "distance": 100,
            "limit": 5,
            "currency": "usd",
            "market": "us",
            "show_to_affiliates": "false",
        }
    )
    rows = []
    for row in body.get("prices") or []:
        candidate = nearby_candidate(row, "price")
        if candidate:
            rows.append(candidate)
    return rows

def same_weekend(option: dict, candidate: dict) -> bool:
    return (
        candidate["origin"] == option["origin_iata"]
        and candidate["destination"] == option["destination_iata"]
        and candidate["depart_on"] == option["depart_on"].isoformat()
        and candidate["return_on"] == option["return_on"].isoformat()
    )

def fetch_nearby(option: dict) -> dict | None:
    candidates = fetch_week_nearby(
        option["origin_iata"],
        option["destination_iata"],
        option["depart_on"],
        option["return_on"],
    )
    if not candidates:
        candidates = fetch_nearest_nearby(
            option["origin_iata"],
            option["destination_iata"],
            option["depart_on"],
            option["return_on"],
        )
    nearby = [row for row in candidates if not same_weekend(option, row)]
    if not nearby:
        return None
    return min(nearby, key=lambda row: float(row["amount"]))

#Saves fare check results to PostgreSQL DB.
def save_check(conn, option: dict) -> None:
    #Retrieves cheapest flight prices from TravelPayouts API.
    fare = fetch_cheapest(
        option["origin_iata"],
        option["destination_iata"],
        option["depart_on"],
        option["return_on"],
    )
    #Determines if fare is available and constructs URL for outbound flight.
    amount = None if fare is None else fare["price"]
    url = None if fare is None else AVIASALES + fare["link"]

    nearby = None if fare is not None else fetch_nearby(option)

    conn.execute(
        """
            insert into fare_checks (trip_option_id, partner, amount, currency, outbound_url,
            nearby_amount, nearby_depart_on, nearby_return_on, nearby_origin, nearby_destination, nearby_url)
            values (%s, 'travelpayouts', %s, 'USD', %s, %s, %s, %s, %s, %s, %s)
        """,
        (option["id"], amount, url,
        None if nearby is None else nearby["amount"],
        None if nearby is None else nearby["depart_on"],
        None if nearby is None else nearby["return_on"],
        None if nearby is None else nearby["origin"],
        None if nearby is None else nearby["destination"],
        None if nearby is None else nearby["url"],
        ),
    )
    print(option["depart_on"], amount, None if nearby is None else nearby["amount"])

def check_trip(conn, trip_id: int) -> None:
    options = conn.execute(
        """
        select
            trip_options.id,
            trips.origin_iata,
            trips.destination_iata,
            trip_options.depart_on,
            trip_options.return_on
        from trip_options
        join trips on trips.id = trip_options.trip_id
        where trips.id = %s and trip_options.depart_on > current_date
        order by trip_options.depart_on
        """,
        (trip_id,),
    ).fetchall()
    if not options:
        raise RuntimeError("This trip has no future date options.")
    for option in options:
        save_check(conn, option)

#Determines which options to scan for fares.
def main() -> None:
    #Establishes connection to PostgreSQL DB as connection object (conn)
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as conn:
        options = conn.execute(
            """
            select
                trip_options.id,
                trips.origin_iata,
                trips.destination_iata,
                trip_options.depart_on,
                trip_options.return_on
            from trip_options
            join trips on trips.id = trip_options.trip_id
            where trips.name = 'Chicago in March'
                and trip_options.depart_on > current_date
            order by trip_options.depart_on
            """
        ).fetchall()
        if not options:
            raise SystemExit("Add future date options to Chicago in March, then run this again.")

        for option in options:
            save_check(conn, option)
        conn.commit()

if __name__ == "__main__":
    main()