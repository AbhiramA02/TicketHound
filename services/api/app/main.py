import os
from pathlib import Path
import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from psycopg.rows import dict_row
from app.check_fare import check_trip
from datetime import date
from pydantic import BaseModel, Field, field_validator
from starlette.middleware.sessions import SessionMiddleware
from app.passwords import hash_password, verify_password

load_dotenv(Path(__file__).resolve().parents[3] / ".env")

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
        code = value.strip().upper()
        if len(code) != 3 or not code.isalpha():
            raise ValueError("Airport codes must be three letters")
        return code

class SignIn(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=8)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email:
            raise ValueError("Email must contain @")
        return email

class UserCreate(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=8)
    home_airport: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email:
            raise ValueError("Email must contain @")
        return email
    
    @field_validator("home_airport")
    @classmethod
    def airport_code(cls, value: str) -> str:
        code = value.strip().upper()
        if len(code) != 3 or not code.isalpha():
            raise ValueError("Airport codes must be three letters")
        return code

#Establishes connection to PostgreSQL DB as connection object (conn)
def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)

def current_user(request: Request) -> dict:
    user_id = request.session.get("user_id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="Sign in required")
    with connect() as conn:
        user = conn.execute(
            """
            select id, email, home_airport
            from users
            where id = %s
            """,
            (user_id,),
        ).fetchone()
    if user is None:
        request.session.clear()
        raise HTTPException(status_code=401, detail="Sign in required")
    return user

#Creates application object, which Uvicorn looks for
app = FastAPI(title="TicketHound API")

app.add_middleware(
    SessionMiddleware, 
    secret_key=os.environ["SESSION_SECRET"],
    same_site="lax",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

#This is what executes when a HTTP GET request is made to the root URL
@app.get("/")
def hello() -> dict[str, str]:
    return {"message": "Hello from TicketHound"}

#This is what executes when a HTTP GET request is made to the health URL
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

@app.post("/users")
def create_user(body: UserCreate, request: Request) -> dict:
    with connect() as conn:
        existing = conn.execute(
            "select id from users where email = %s",
            (body.email,),
        ).fetchone()
        if existing is not None:
            raise HTTPException(status_code=409, detail = "User already exists")

        user = conn.execute(
            """
            insert into users (email, password_hash, home_airport)
            values (%s, %s, %s)
            returning id, email, home_airport
            """,
            (body.email, hash_password(body.password), body.home_airport),
        ).fetchone()
        conn.commit()
    request.session["user_id"] = user["id"]
    return user

@app.post("/session")
def sign_in(body: SignIn, request: Request) -> dict:
    with connect() as conn:
        user = conn.execute(
            """
            select id, email, home_airport, password_hash
            from users
            where email = %s
            """,
            (body.email,),
        ).fetchone()

    if user is None or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    request.session["user_id"] = user["id"]
    return {
        "id": user["id"],
        "email": user["email"],
        "home_airport": user["home_airport"],
    }

@app.get("/session")
def read_session(request: Request) -> dict:
    return current_user(request)

@app.delete("/session")
def sign_out(request: Request) -> dict[str, str]:
    request.session.clear()
    return {"status": "signed_out"}

#This is what executes when a HTTP GET request is made to the trips URL, it returns a list of all trips.
@app.get("/trips")
def list_trips(request: Request) -> list[dict]:
    user = current_user(request)
    with connect() as conn:
        return conn.execute(
            """
            select id, name, origin_iata, destination_iata
            from trips
            where user_id = %s
            order by id desc
            """,
            (user["id"],),
        ).fetchall()

#This executes when the Create Trip button is clicked in the React Frontend.
@app.post("/trips")
def create_trip(body: TripCreate, request: Request) -> dict:
    user = current_user(request)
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
            values (%s, %s, %s, %s)
            returning id, name, origin_iata, destination_iata
            """,
            (user["id"], body.name.strip(), body.origin_iata, body.destination_iata),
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
    return read_trip(trip["id"], request)

#This is what executes when a HTTP GET request is made to the trips/{trip_id} URL
@app.get("/trips/{trip_id}")
def read_trip(trip_id: int, request: Request) -> dict:
    user = current_user(request)
    with connect() as conn:
        #Retrieves trip details using specific trip_id
        trip = conn.execute(
            """
            select id, name, origin_iata, destination_iata
            from trips
            where id = %s and user_id = %s
            """,
            (trip_id, user["id"]),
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
                latest.amount - previous.amount as change,
                last_real.amount as last_real_amount,
                last_real.checked_at as last_real_checked_at,
                latest.nearby_amount,
                latest.nearby_depart_on,
                latest.nearby_return_on,
                latest.nearby_origin,
                latest.nearby_destination,
                latest.nearby_url
            from trip_options
            left join lateral (
                select amount, currency, outbound_url, checked_at, nearby_amount, nearby_depart_on, nearby_return_on, nearby_origin, nearby_destination, nearby_url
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
            left join lateral (
                select amount, checked_at
                from fare_checks
                where trip_option_id = trip_options.id and amount is not null
                order by checked_at desc
                limit 1
            ) as last_real on true
            where trip_options.trip_id = %s and trip_options.depart_on > current_date
            order by latest.amount asc nulls last, trip_options.depart_on
            """,
            (trip_id,),
        ).fetchall()

    trip["options"] = options
    return trip

#This is what executes when the Check Fare button is clicked in the React Frontend.
@app.post("/trips/{trip_id}/check")
def check_trip_fares(trip_id: int, request: Request) -> dict:
    user = current_user(request)
    with connect() as conn:
        trip = conn.execute("select id from trips where id = %s and user_id = %s", (trip_id, user["id"])).fetchone()
        if trip is None:
            raise HTTPException(status_code=404, detail="Trip not found")
        try:
            check_trip(conn, trip_id)
        except RuntimeError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        conn.commit()
    return read_trip(trip_id, request)