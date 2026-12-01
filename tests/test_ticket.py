import sqlite3

import pytest

from app.auth import AuthService
from app.database import get_connection, block_seat
from app.persons import Passenger
from app.ticket_service import (
    TicketService,
    SeatNotFoundError,
    SeatUnavailableError,
    CashierNotFoundError,
)

@pytest.fixture
def cashier_id(test_db):
    return AuthService(test_db).register_cashier("Ірина", "Шевченко", "irina", "secret123").id

@pytest.fixture
def ticket_service(test_db):
    return TicketService(test_db)

def free_seat_id(db_path):
    with get_connection(db_path) as connection:
        return connection.execute("SELECT id FROM seats WHERE status = 'free' ORDER BY id LIMIT 1").fetchone()[0]

def seat_status(db_path, seat_id):
    with get_connection(db_path) as connection:
        return connection.execute("SELECT status FROM seats WHERE id = ?", (seat_id,)).fetchone()[0]

def sell(service, seat_id, cashier_id, document="AA123456", method="cash"):
    return service.sell_ticket(seat_id, cashier_id, "Олена", "Коваль", document, method)

# валідація пасажира без бд

def test_passenger_is_created_with_valid_data():
    passenger = Passenger("Олена", "Коваль", "AA123456")

    assert passenger.first_name == "Олена"
    assert passenger.document_number == "AA123456"

def test_passenger_rejects_empty_document_number():
    with pytest.raises(ValueError, match="Document number"):
        Passenger("Олена", "Коваль", "  ")

def test_passenger_rejects_empty_last_name():
    with pytest.raises(ValueError, match="Last name"):
        Passenger("Олена", "", "AA123456")

def test_passenger_strips_surrounding_spaces():
    passenger = Passenger("  Олена ", "Коваль", " AA123456 ")

    assert passenger.first_name == "Олена"
    assert passenger.document_number == "AA123456"

# сервіс продажу з тестовою бд

def test_sale_creates_active_ticket(ticket_service, cashier_id, test_db):
    seat_id = free_seat_id(test_db)

    ticket = sell(ticket_service, seat_id, cashier_id)

    assert ticket["status"] == "active"
    assert ticket["seat_id"] == seat_id
    assert ticket["sold_at"]

def test_sale_sets_seat_to_occupied(ticket_service, cashier_id, test_db):
    seat_id = free_seat_id(test_db)

    sell(ticket_service, seat_id, cashier_id)

    assert seat_status(test_db, seat_id) == "occupied"

def test_sale_price_equals_seat_price(ticket_service, cashier_id, test_db):
    seat_id = free_seat_id(test_db)
    with get_connection(test_db) as connection:
        seat_price = connection.execute("SELECT price FROM seats WHERE id = ?", (seat_id,)).fetchone()[0]

    ticket = sell(ticket_service, seat_id, cashier_id)

    assert ticket["price"] == seat_price

def test_sale_creates_payment_with_matching_amount(ticket_service, cashier_id, test_db):
    seat_id = free_seat_id(test_db)

    ticket = sell(ticket_service, seat_id, cashier_id, method="card")

    with get_connection(test_db) as connection:
        payment = connection.execute(
            "SELECT amount, method FROM payments WHERE ticket_id = ?", (ticket["ticket_id"],)
        ).fetchone()

    assert payment["amount"] == ticket["price"]
    assert payment["method"] == "card"

def test_same_passenger_document_reuses_passenger(ticket_service, cashier_id, test_db):
    with get_connection(test_db) as connection:
        seat_ids = [row[0] for row in connection.execute("SELECT id FROM seats WHERE status = 'free' ORDER BY id LIMIT 2")]

    first = sell(ticket_service, seat_ids[0], cashier_id, document="AA123456")
    second = sell(ticket_service, seat_ids[1], cashier_id, document="AA123456")

    assert first["passenger_id"] == second["passenger_id"]

def test_sale_of_occupied_seat_is_rejected(ticket_service, cashier_id, test_db):
    seat_id = free_seat_id(test_db)
    sell(ticket_service, seat_id, cashier_id)

    with pytest.raises(SeatUnavailableError):
        sell(ticket_service, seat_id, cashier_id, document="BB654321")

def test_sale_of_blocked_seat_is_rejected(ticket_service, cashier_id, test_db):
    seat_id = free_seat_id(test_db)
    assert block_seat(seat_id, test_db) is True

    with pytest.raises(SeatUnavailableError):
        sell(ticket_service, seat_id, cashier_id)

def test_sale_of_nonexistent_seat_is_rejected(ticket_service, cashier_id):
    with pytest.raises(SeatNotFoundError):
        sell(ticket_service, 999_999, cashier_id)

def test_sale_with_unknown_cashier_is_rejected_and_seat_stays_free(ticket_service, test_db):
    seat_id = free_seat_id(test_db)

    with pytest.raises(CashierNotFoundError):
        sell(ticket_service, seat_id, 999_999)

    assert seat_status(test_db, seat_id) == "free"

def test_sale_with_unsupported_payment_method_creates_nothing(ticket_service, cashier_id, test_db):
    seat_id = free_seat_id(test_db)

    with pytest.raises(ValueError, match="payment method"):
        sell(ticket_service, seat_id, cashier_id, method="bitcoin")

    assert seat_status(test_db, seat_id) == "free"

def test_sale_with_empty_passenger_name_is_rejected(ticket_service, cashier_id, test_db):
    seat_id = free_seat_id(test_db)

    with pytest.raises(ValueError):
        ticket_service.sell_ticket(seat_id, cashier_id, "", "Коваль", "AA123456", "cash")

    assert seat_status(test_db, seat_id) == "free"

def test_database_rejects_second_active_ticket_for_same_seat(test_db, cashier_id, ticket_service):
    seat_id = free_seat_id(test_db)
    sell(ticket_service, seat_id, cashier_id)

    with get_connection(test_db) as connection:
        passenger_id = connection.execute("SELECT id FROM passengers LIMIT 1").fetchone()[0]

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO tickets (passenger_id, cashier_id, seat_id, price, status, sold_at) "
                "VALUES (?, ?, ?, 100, 'active', '2026-01-01T00:00:00')",
                (passenger_id, cashier_id, seat_id),
            )