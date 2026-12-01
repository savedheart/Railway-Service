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


class RefundService:

    def __init__(self, db_path=DB_PATH, penalty_rate=0.10):
        if not 0 <= penalty_rate <= 1:
            raise ValueError("penalty_rate must be between 0 and 1")
        self._db_path = db_path
        self._penalty_rate = penalty_rate

    def refund_ticket(self, ticket_id: int, cashier_id: int) -> dict:
        with get_connection(self._db_path) as connection:
            connection.execute("BEGIN IMMEDIATE")

            cashier = connection.execute(
                "SELECT id FROM cashiers WHERE id = ?", (cashier_id,)
            ).fetchone()
            if cashier is None:
                raise CashierNotFoundError("Cashier not found")

            ticket = connection.execute(
                "SELECT id, seat_id, price, status FROM tickets WHERE id = ?",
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
            penalty = round(price * self._penalty_rate)
            amount = price - penalty
            refunded_at = datetime.now().isoformat(timespec="seconds")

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
        ))