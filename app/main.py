import sqlite3

from datetime import date
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel

from app.auth import AuthService
from app.database import get_connection, init_db, seed_db, block_seat, release_seat
from app.search_service import SearchService
from app.refund_service import (
    RefundService, TicketNotFoundError, TicketAlreadyRefundedError,
    TicketNotActiveError, CashierNotFoundError as RefundCashierNotFoundError,
    TripAlreadyDepartedError,
)
from app.report_service import ReportService
from app.ticket_service import (
    TicketService,
    CashierNotFoundError,
    SeatNotFoundError,
    SeatUnavailableError,
)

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

auth_service = AuthService()
ticket_service = TicketService()
refund_service = RefundService()
report_service = ReportService()

class LoginRequest(BaseModel):
    username: str
    password: str

class TicketRequest(BaseModel):
    seat_id: int
    first_name: str
    last_name: str
    document_number: str
    payment_method: str

def get_current_cashier_id(x_auth_token: str | None = Header(default=None)) -> int:
    cashier_id = auth_service.get_cashier_id(x_auth_token) if x_auth_token else None

    if cashier_id is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    return cashier_id

@app.post("/auth/login")
def login(body: LoginRequest):
    token = auth_service.login(body.username, body.password)

    if token is None:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return {"token": token}

@app.post("/tickets", status_code=201)
def sell_ticket(body: TicketRequest, cashier_id: int = Depends(get_current_cashier_id)):
    try:
        return ticket_service.sell_ticket(
            body.seat_id,
            cashier_id,
            body.first_name,
            body.last_name,
            body.document_number,
            body.payment_method,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except SeatNotFoundError:
        raise HTTPException(status_code=404, detail="Seat not found")
    except SeatUnavailableError:
        raise HTTPException(status_code=409, detail="Seat is unavailable")
    except CashierNotFoundError:
        raise HTTPException(status_code=401, detail="Not authenticated")

@app.post("/tickets/{ticket_id}/refund")
def refund_ticket(ticket_id: int, cashier_id: int = Depends(get_current_cashier_id)):
    try:
        return refund_service.refund_ticket(ticket_id, cashier_id)
    except TicketNotFoundError:
        raise HTTPException(status_code=404, detail="Ticket not found")
    except (TicketAlreadyRefundedError, TicketNotActiveError, TripAlreadyDepartedError):
        raise HTTPException(status_code=409, detail="Ticket cannot be refunded")
    except RefundCashierNotFoundError:
        raise HTTPException(status_code=401, detail="Not authenticated")


@app.get("/reports/daily")
def get_daily_report(report_date: date, cashier_id: int = Depends(get_current_cashier_id)):
    return report_service.daily_report(report_date)