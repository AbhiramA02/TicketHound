#Connects PostgreSQL DB to External Flight Pricing API and retrieves cheapest flight prices.
import os
from pathlib import Path 

import httpx
import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

#Loads environment variables from .env file
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

AVIASALES = "httpss://www.aviasales.com"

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

def main() -> None:
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as conn:
        option = conn.execute(
            """
                select
                    trip_options.id,
                    trips.origin_iata,
                    trips.destination_iata,
                    trip_options.depart_on,
                    trip_options.return_on
                from trip_options
                join trips on trips.id = trip_options.trip_id
                where trip_options.depart_on > current_date
                order by trip_options.depart_on
                limit 1
            """
        ).fetchone()
        if option is None:
            raise SystemExit("Add a trip option with a future depart_on, then run this again.")

        fare = fetch_cheapest(
            option["origin_iata"],
            option["destination_iata"],
            option["depart_on"],
            option["return_on"]
        )
        amount = None if fare is None else fare["price"]
        url = None if fare is None else AVIASALES + fare["link"]
        conn.execute(
            """
                insert into fare_checks (trip_option_id, partner, amount, currency, outbound_url)
                values (%s, 'travelpayouts', %s, 'USD', %s)
            """,
            (option["id"], amount, url),
        )
        conn.commit()
        print(option["depart_on"], amount, url)

if __name__ == "__main__":
    main()