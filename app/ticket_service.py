import sqlite3

from datetime import datetime

from app.database import DB_PATH, get_connection
from app.persons import Passenger

PAYMENT_METHODS = ("cash", "card")

class TicketError(Exception):
    pass

class SeatNotFoundError(TicketError):
    pass

class SeatUnavailableError(TicketError):
    pass

class CashierNotFoundError(TicketError):
    pass

class TicketService:
    def __init__(self, db_path=DB_PATH):
        self._db_path = db_path

    def sell_ticket(self, seat_id: int, cashier_id: int, first_name: str, last_name: str,
                    document_number: str, payment_method: str) -> dict:
        passenger = Passenger(first_name, last_name, document_number)

        if payment_method not in PAYMENT_METHODS:
            raise ValueError("Unsupported payment method")

        with get_connection(self._db_path) as connection:
            connection.execute("BEGIN IMMEDIATE")

            cashier = connection.execute("SELECT id FROM cashiers WHERE id = ?", (cashier_id,)).fetchone()
            if cashier is None:
                raise CashierNotFoundError("Cashier not found")

            seat = connection.execute("SELECT id, price FROM seats WHERE id = ?", (seat_id,)).fetchone()
            if seat is None:
                raise SeatNotFoundError("Seat not found")

            blocked = connection.execute(
                "UPDATE seats SET status = 'blocked' WHERE id = ? AND status = 'free'", (seat_id,)
            ).rowcount == 1
            if not blocked:
                raise SeatUnavailableError("Seat is unavailable")

            occupied = connection.execute(
                "UPDATE seats SET status = 'occupied' WHERE id = ? AND status = 'blocked'", (seat_id,)
            ).rowcount == 1
            if not occupied:
                raise SeatUnavailableError("Seat is unavailable")

            row = connection.execute(
                "SELECT id FROM passengers WHERE document_number = ?", (passenger.document_number,)
            ).fetchone()

            if row is None:
                passenger_id = connection.execute(
                    "INSERT INTO passengers (first_name, last_name, document_number) VALUES (?, ?, ?)",
                    (passenger.first_name, passenger.last_name, passenger.document_number),
                ).lastrowid
            else:
                passenger_id = row["id"]

            sold_at = datetime.now().isoformat(timespec="seconds")
            price = seat["price"]

            try:
                ticket_id = connection.execute(
                    "INSERT INTO tickets (passenger_id, cashier_id, seat_id, price, status, sold_at) "
                    "VALUES (?, ?, ?, ?, 'active', ?)",
                    (passenger_id, cashier_id, seat_id, price, sold_at),
                ).lastrowid
            except sqlite3.IntegrityError:
                raise SeatUnavailableError("Seat is unavailable")

            connection.execute(
                "INSERT INTO payments (ticket_id, amount, method, paid_at) VALUES (?, ?, ?, ?)",
                (ticket_id, price, payment_method, sold_at),
            )

        return {
            "ticket_id": ticket_id,
            "seat_id": seat_id,
            "passenger_id": passenger_id,
            "price": price,
            "status": "active",
            "sold_at": sold_at,
        }