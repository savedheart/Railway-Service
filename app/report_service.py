from datetime import date
from dataclasses import dataclass, asdict
from app.database import DB_PATH, get_connection


@dataclass(frozen=True)
class DailyReport:
    date: str
    tickets_sold: int
    gross_sales: int
    active_tickets: int
    active_ticket_value: int
    refund_count: int
    refund_amount: int
    refund_penalties: int
    net_revenue: int


class ReportService:
    def __init__(self, db_path=DB_PATH):
        self._db_path = db_path

    def daily_report(self, report_date: str | date) -> dict:
        day = report_date.isoformat() if isinstance(report_date, date) else str(report_date)

        date.fromisoformat(day)

        with get_connection(self._db_path) as connection:
            sales = connection.execute(
                "SELECT COUNT(*) AS count, COALESCE(SUM(price), 0) AS total "
                "FROM tickets WHERE status IN ('active', 'cancelled') AND substr(sold_at, 1, 10) = ?",
                (day,)
            ).fetchone()
            refunds = connection.execute(
                "SELECT COUNT(*) AS count, COALESCE(SUM(penalty), 0) AS penalties, "
                "COALESCE(SUM(amount), 0) AS total "
                "FROM refunds WHERE substr(refunded_at, 1, 10) = ?",
                (day,)
            ).fetchone()
            active = connection.execute(
                "SELECT COUNT(*) AS count, COALESCE(SUM(price), 0) AS total "
                "FROM tickets WHERE status = 'active' AND substr(sold_at, 1, 10) = ?",
                (day,)
            ).fetchone()

        gross_sales = sales["total"]
        refunded_amount = refunds["total"]
        return asdict(DailyReport(
            date=day,
            tickets_sold=sales["count"],
            gross_sales=gross_sales,
            active_tickets=active["count"],
            active_ticket_value=active["total"],
            refund_count=refunds["count"],
            refund_amount=refunded_amount,
            refund_penalties=refunds["penalties"],
            net_revenue=gross_sales - refunded_amount,
        ))
