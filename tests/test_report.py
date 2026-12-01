from datetime import date
from app.auth import AuthService
from app.database import get_connection
from app.ticket_service import TicketService
from app.refund_service import RefundService
from app.report_service import ReportService


def test_daily_report_empty_day(test_db):
    report = ReportService(test_db).daily_report(date.today())
    assert report["tickets_sold"] == 0
    assert report["gross_sales"] == 0
    assert report["refund_count"] == 0
    assert report["net_revenue"] == 0


def test_daily_report_counts_sale_and_refund(test_db):
    cashier = AuthService(test_db).register_cashier("Ірина", "Шевченко", "irina", "secret123")
    with get_connection(test_db) as connection:
        seat_id = connection.execute("SELECT id FROM seats WHERE status='free' ORDER BY id LIMIT 1").fetchone()[0]

    ticket = TicketService(test_db).sell_ticket(
        seat_id, cashier.id, "Олена", "Коваль", "AA123456", "card"
    )
    sold_day = ticket["sold_at"][:10]
    before_refund = ReportService(test_db).daily_report(sold_day)
    assert before_refund["tickets_sold"] == 1
    assert before_refund["gross_sales"] == ticket["price"]
    assert before_refund["active_tickets"] == 1

    refund = RefundService(test_db).refund_ticket(ticket["ticket_id"], cashier.id)
    after_refund = ReportService(test_db).daily_report(sold_day)
    assert after_refund["refund_count"] == 1
    assert after_refund["refund_amount"] == refund["refund_amount"]
    assert after_refund["refund_penalties"] == refund["penalty"]
    assert after_refund["active_tickets"] == 0
    assert after_refund["net_revenue"] == ticket["price"] - refund["refund_amount"]


def test_daily_report_rejects_invalid_date(test_db):
    import pytest
    with pytest.raises(ValueError):
        ReportService(test_db).daily_report("not-a-date")