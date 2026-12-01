import pytest

from app.auth import AuthService
from app.database import get_connection
from app.ticket_service import TicketService
from app.refund_service import (
    RefundService, TicketNotFoundError, TicketAlreadyRefundedError,
    TicketNotActiveError, CashierNotFoundError,
)


@pytest.fixture
def refund_context(test_db):
    cashier = AuthService(test_db).register_cashier("Ірина", "Шевченко", "irina", "secret123")
    with get_connection(test_db) as connection:
        seat_id = connection.execute("SELECT id FROM seats WHERE status='free' ORDER BY id LIMIT 1").fetchone()[0]
    ticket = TicketService(test_db).sell_ticket(
        seat_id, cashier.id, "Олена", "Коваль", "AA123456", "cash"
    )
    return test_db, cashier.id, ticket


def test_refund_returns_amount_and_releases_seat(refund_context):
    db, cashier_id, ticket = refund_context
    result = RefundService(db).refund_ticket(ticket["ticket_id"], cashier_id)

    assert result["status"] == "refunded"
    assert result["penalty"] == round(ticket["price"] * 0.10)
    assert result["refund_amount"] == ticket["price"] - result["penalty"]
    with get_connection(db) as connection:
        assert connection.execute("SELECT status FROM tickets WHERE id=?", (ticket["ticket_id"],)).fetchone()[0] == "cancelled"
        assert connection.execute("SELECT status FROM seats WHERE id=?", (ticket["seat_id"],)).fetchone()[0] == "free"
        assert connection.execute("SELECT COUNT(*) FROM refunds WHERE ticket_id=?", (ticket["ticket_id"],)).fetchone()[0] == 1


def test_refund_unknown_ticket_is_rejected(refund_context):
    db, cashier_id, _ = refund_context
    with pytest.raises(TicketNotFoundError):
        RefundService(db).refund_ticket(999999, cashier_id)


def test_refund_unknown_cashier_is_rejected(refund_context):
    db, _, ticket = refund_context
    with pytest.raises(CashierNotFoundError):
        RefundService(db).refund_ticket(ticket["ticket_id"], 999999)


def test_ticket_cannot_be_refunded_twice(refund_context):
    db, cashier_id, ticket = refund_context
    service = RefundService(db)
    service.refund_ticket(ticket["ticket_id"], cashier_id)
    with pytest.raises(TicketAlreadyRefundedError):
        service.refund_ticket(ticket["ticket_id"], cashier_id)


def test_refund_rejects_non_active_ticket(refund_context):
    db, cashier_id, ticket = refund_context
    with get_connection(db) as connection:
        connection.execute("UPDATE tickets SET status='cancelled' WHERE id=?", (ticket["ticket_id"],))
    with pytest.raises(TicketNotActiveError):
        RefundService(db).refund_ticket(ticket["ticket_id"], cashier_id)


def test_penalty_rate_validation(test_db):
    with pytest.raises(ValueError):
        RefundService(test_db, penalty_rate=1.5)