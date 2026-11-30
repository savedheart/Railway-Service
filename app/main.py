import sqlite3

from datetime import date
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException

from app.database import get_connection, init_db, seed_db, block_seat, release_seat
from app.search_service import SearchService

from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    seed_db()
    yield

app = FastAPI(title="Railway Service", version="1.0.0", lifespan=lifespan)

BASE_DIR = Path(__file__).resolve().parent.parent

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE_DIR / "templates" / "index.html")

search_service = SearchService()

@app.get("/status")
def get_status():
    try:
        with get_connection() as connection:
            connection.execute("SELECT 1").fetchone()
    except sqlite3.Error:
        raise HTTPException(status_code=503, detail="Database unavailable")

    return {
        "status": "ok",
        "database": "up"
    }

@app.get("/trips")
def search_trips(departure_station: str, arrival_station: str, travel_date: date, carriage_type: str | None = None):
    return search_service.search_trips(departure_station, arrival_station, travel_date.isoformat(), carriage_type)

@app.get("/trips/{trip_id}/seats")
def get_available_seats(trip_id: int, carriage_type: str | None = None):
    with get_connection() as connection:
        trip = connection.execute("SELECT id FROM trips WHERE id = ?", (trip_id,)).fetchone()

    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")

    return search_service.find_available_seats(trip_id, carriage_type)

@app.post("/seats/{seat_id}/block")
def reserve_seat(seat_id: int):
    with get_connection() as connection:
        seat = connection.execute("SELECT id FROM seats WHERE id = ?", (seat_id,)).fetchone()

    if seat is None:
        raise HTTPException(status_code=404, detail="Seat not found")

    # Намагаюся заблокувати вільне місце
    if not block_seat(seat_id):
        raise HTTPException(status_code=409, detail="Seat is unavailable")

    return {
        "seat_id": seat_id,
        "status": "blocked"
    }

@app.post("/seats/{seat_id}/release")
def cancel_reservation(seat_id: int):
    with get_connection() as connection:
        seat = connection.execute("SELECT id FROM seats WHERE id = ?", (seat_id,)).fetchone()

    if seat is None:
        raise HTTPException(status_code=404, detail="Seat not found")

    if not release_seat(seat_id):
        raise HTTPException(status_code=409, detail="Seat is not blocked")

    return {
        "seat_id": seat_id,
        "status": "free"
    }