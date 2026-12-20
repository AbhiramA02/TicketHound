import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from psycopg.rows import dict_row

from app.check_fare import check_trip

load_dotenv(Path(__file__).resolve().parents[3] / ".env")

#Creates application object, which Uvicorn looks for
app = FastAPI(title="TicketHound API")

#Configures CORS to allow requests from React Frontend to FastAPI Backend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

#Establishes connection to PostgreSQL DB as connection object (conn)
def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)

#This is what executes when a HTTP GET request is made to the root URL
@app.get("/")
def hello() -> dict[str, str]:
    return {"message": "Hello from TicketHound"}

#This is what executes when a HTTP GET request is made to the health URL
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

#This is what executes when a HTTP GET request is made to the trips/{trip_id} URL
@app.get("/trips/{trip_id}")
def read_trip(trip_id: int) -> dict:
    with connect() as conn:
        #Retrieves trip details using specific trip_id
        trip = conn.execute(
            """
            select id, name, origin_iata, destination_iata
            from trips
            where id = %s
            """,
            (trip_id,),
        ).fetchone()
        if trip is None:
            raise HTTPException(status_code=404, detail="Trip not found")

        #Retrieves all options for a specific trip
        options = conn.execute(
            """
            select
                trip_options.id,
                trip_options.depart_on,
                trip_options.return_on,
                latest.amount,
                latest.currency,
                latest.outbound_url,
                latest.checked_at,
                previous.amount as previous_amount,
                latest.amount - previous.amount as change
            from trip_options
            join lateral (
                select amount, currency, outbound_url, checked_at
                from fare_checks
                where trip_option_id = trip_options.id
                order by checked_at desc
                limit 1
            ) as latest on true
            left join lateral (
                select amount
                from fare_checks
                where trip_option_id = trip_options.id and checked_at < latest.checked_at
                order by checked_at desc
                limit 1
            ) as previous on true
            where trip_options.trip_id = %s and trip_options.depart_on > current_date
            order by latest.amount asc nulls last, trip_options.depart_on
            """,
            (trip_id,),
        ).fetchall()

    trip["options"] = options
    return trip

@app.post("/trips/{trip_id}/check")
def check_trip_fares(trip_id: int) -> dict:
    with connect() as conn:
        trip = conn.execute("select id from trips where id = %s", (trip_id,)).fetchone()
        if trip is None:
            raise HTTPException(status_code=404, detail="Trip not found")
        try:
            check_trip(conn, trip_id)
        except RuntimeError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        conn.commit()
    return read_trip(trip_id)