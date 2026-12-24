import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from psycopg.rows import dict_row

from app.check_fare import check_trip

from datetime import date

from pydantic import BaseModel, Field, field_validator

class DatePair(BaseModel):
    depart_on:date
    return_on: date

class TripCreate(BaseModel):
    name: str = Field(min_length=1)
    origin_iata: str
    destination_iata: str
    options: list[DatePair] = Field(min_length=1)
    
    #Airport Code Validator
    @field_validator("origin_iata", "destination_iata")
    @classmethod
    def airport_code(cls, value: str) -> str:
        if len(value) != 3 or not value.isalpha():
            raise ValueError("Airport codes must be three letters")
        return value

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

#This is what executes when a HTTP GET request is made to the trips URL, it returns a list of all trips.
@app.get("/trips")
def list_trips() -> list[dict]:
    with connect() as conn:
        return conn.execute(
            """
            select id, name, origin_iata, destination_iata
            from trips
            order by id desc
            """,
        ).fetchall()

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
            left join lateral (
                select amount, currency, outbound_url, checked_at
                from fare_checks
                where trip_option_id = trip_options.id
                order by checked_at desc
                limit 1
            ) as latest on true
            left join lateral (
                select amount
                from fare_checks
                where trip_option_id = trip_options.id and latest.checked_at is not null and checked_at < latest.checked_at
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

#This is what executes when the Check Fare button is clicked in the React Frontend.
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

#This executes when the Create Trip button is clicked in the React Frontend.
@app.post("/trips")
def create_trip(body: TripCreate) -> dict:
    #Validates that the origin and destination are different.
    if body.origin_iata == body.destination_iata:
        raise HTTPException(status_code=400, detail="Origin and destination must differ")

    seen: set[tuple[date, date]] = set()

    for option in body.options:
        if option.return_on < option.depart_on:
            raise HTTPException(status_code=400, detail="Return date must be on or after departure date")

        pair = (option.depart_on, option.return_on)

        if pair in seen:
            raise HTTPException(status_code=400, detail="Each weekend dates must be unique")

        seen.add(pair)
    
    with connect() as conn:
        trip = conn.execute(
            """
            insert into trips (user_id, name, origin_iata, destination_iata)
            values (1, %s, %s, %s)
            returning id, name, origin_iata, destination_iata
            """,
            (body.name.strip(), body.origin_iata, body.destination_iata),
        ).fetchone()

        for option in body.options:
            conn.execute(
                """
                insert into trip_options (trip_id, depart_on, return_on)
                values (%s, %s, %s)
                """,
                (trip["id"], option.depart_on, option.return_on),
            )
        
        conn.commit()
    return read_trip(trip["id"])