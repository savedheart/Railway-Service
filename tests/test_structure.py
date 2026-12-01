from fastapi.routing import APIRoute
from app.main import app


def test_refund_and_report_api_routes_are_registered():
    routes = {(route.path, tuple(sorted(route.methods or [])))
              for route in app.routes if isinstance(route, APIRoute)}
    assert ("/tickets/{ticket_id}/refund", ("POST",)) in routes
    assert ("/reports/daily", ("GET",)) in routes


def test_original_core_api_routes_remain_registered():
    paths = {route.path for route in app.routes}
    assert "/" in paths
    assert "/status" in paths
    assert "/trips" in paths
    assert "/tickets" in paths
    assert "/auth/login" in paths


def test_refund_and_report_api_endpoints(test_db, monkeypatch):
    from fastapi.testclient import TestClient
    from app import main
    from app.auth import AuthService
    from app.database import get_connection
    from app.ticket_service import TicketService
    from app.refund_service import RefundService
    from app.report_service import ReportService

    cashier = AuthService(test_db).register_cashier("Ірина", "Шевченко", "apiuser", "secret123")
    with get_connection(test_db) as connection:
        seat_id = connection.execute(
            "SELECT id FROM seats WHERE status='free' ORDER BY id LIMIT 1"
        ).fetchone()[0]
    ticket = TicketService(test_db).sell_ticket(
        seat_id, cashier.id, "Олена", "Коваль", "API12345", "cash"
    )
    monkeypatch.setattr(main, "refund_service", RefundService(test_db))
    monkeypatch.setattr(main, "report_service", ReportService(test_db))
    main.app.dependency_overrides[main.get_current_cashier_id] = lambda: cashier.id
    try:
        with TestClient(main.app) as client:
            response = client.post(f"/tickets/{ticket['ticket_id']}/refund")
            assert response.status_code == 200
            assert response.json()["status"] == "refunded"

            report = client.get("/reports/daily", params={"report_date": ticket["sold_at"][:10]})
            assert report.status_code == 200
            assert report.json()["refund_count"] == 1
    finally:
        main.app.dependency_overrides.clear()


def test_smoke_application_status_and_homepage():
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as client:
        status = client.get("/status")
        homepage = client.get("/")
        assert status.status_code == 200
        assert status.json()["status"] == "ok"
        assert status.json()["database"] == "up"
        assert homepage.status_code == 200
        assert "Railway" in homepage.text
