from datetime import datetime
from dataclasses import dataclass, asdict
from app.database import DB_PATH, get_connection


@dataclass(frozen=True)
class Refund:
    ticket_id: int
    status: str
    price: int
    penalty: int
    refund_amount: int
    refunded_at: str
    penalty_rate: float


class RefundError(Exception):
    pass


class TicketNotFoundError(RefundError):
    pass


class TicketAlreadyRefundedError(RefundError):
    pass


class TicketNotActiveError(RefundError):
    pass


class CashierNotFoundError(RefundError):
    pass


class TripAlreadyDepartedError(RefundError):
    pass


PENALTY_SCALE = (
    (30, 0.01),
    (15, 0.05),
    (1, 0.10),
    (0, 0.30),
)


def penalty_rate_for(departure: datetime, now: datetime) -> float:
    if departure <= now:
        raise TripAlreadyDepartedError("Trip has already departed")
    days_left = (departure.date() - now.date()).days
    for min_days, rate in PENALTY_SCALE[:-1]:
        if days_left >= min_days:
            return rate
    return PENALTY_SCALE[-1][1]


class RefundService:

    def __init__(self, db_path=DB_PATH, penalty_rate=None):
        if penalty_rate is not None and not 0 <= penalty_rate <= 1:
            raise ValueError("penalty_rate must be between 0 and 1")
        self._db_path = db_path
        self._penalty_rate = penalty_rate

    def refund_ticket(self, ticket_id: int, cashier_id: int, now: datetime = None) -> dict:
        now = now or datetime.now()
        with get_connection(self._db_path) as connection:
            connection.execute("BEGIN IMMEDIATE")

            cashier = connection.execute(
                "SELECT id FROM cashiers WHERE id = ?", (cashier_id,)
            ).fetchone()
            if cashier is None:
                raise CashierNotFoundError("Cashier not found")

            ticket = connection.execute(
                "SELECT t.id, t.seat_id, t.price, t.status, tr.departure_time "
                "FROM tickets t "
                "JOIN seats s ON s.id = t.seat_id "
                "JOIN carriages c ON c.id = s.carriage_id "
                "JOIN trips tr ON tr.id = c.trip_id "
                "WHERE t.id = ?",
                (ticket_id,)
            ).fetchone()
            if ticket is None:
                raise TicketNotFoundError("Ticket not found")

            existing = connection.execute(
                "SELECT id FROM refunds WHERE ticket_id = ?", (ticket_id,)
            ).fetchone()
            if existing is not None:
                raise TicketAlreadyRefundedError("Ticket has already been refunded")

            if ticket["status"] != "active":
                raise TicketNotActiveError("Ticket is not active")

            price = ticket["price"]
            if self._penalty_rate is None:
                departure = datetime.fromisoformat(ticket["departure_time"])
                rate = penalty_rate_for(departure, now)
            else:
                rate = self._penalty_rate
            penalty = round(price * rate)
            amount = price - penalty
            refunded_at = now.isoformat(timespec="seconds")

            connection.execute(
                "INSERT INTO refunds (ticket_id, cashier_id, penalty, amount, refunded_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (ticket_id, cashier_id, penalty, amount, refunded_at)
            )
            connection.execute(
                "UPDATE tickets SET status = 'cancelled' WHERE id = ? AND status = 'active'",
                (ticket_id,)
            )
            connection.execute(
                "UPDATE seats SET status = 'free' WHERE id = ? AND status = 'occupied'",
                (ticket["seat_id"],)
            )

        return asdict(Refund(
            ticket_id=ticket_id,
            status="refunded",
            price=price,
            penalty=penalty,
            refund_amount=amount,
            refunded_at=refunded_at,
            penalty_rate=rate,
        ))