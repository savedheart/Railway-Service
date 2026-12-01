from datetime import date, timedelta

import pytest

from app.auth import AuthService
from app.database import block_seat
from app.search_service import SearchService
from app.ticket_service import TicketService, SeatUnavailableError

TOMORROW = (date.today() + timedelta(days=1)).isoformat()

@pytest.fixture
def services(test_db):
    return {
        "search": SearchService(test_db),
        "auth": AuthService(test_db),
        "tickets": TicketService(test_db),
    }

def test_full_sale_flow_search_login_sell(services):
    trips = services["search"].search_trips("Київ", "Львів", TOMORROW)
    assert len(trips) == 1
    trip_id = trips[0]["trip_id"]

    cashier = services["auth"].register_cashier("Ірина", "Шевченко", "irina", "secret123")
    token = services["auth"].login("irina", "secret123")
    assert services["auth"].get_cashier_id(token) == cashier.id

    seat = services["search"].find_available_seats(trip_id, "coupe")[0]
    ticket = services["tickets"].sell_ticket(
        seat["seat_id"], cashier.id, "Олена", "Коваль", "AA123456", "cash"
    )

    assert ticket["status"] == "active"
    assert ticket["price"] == seat["price"]

def test_sold_seat_disappears_from_search_results(services, test_db):
    trip_id = services["search"].search_trips("Київ", "Львів", TOMORROW)[0]["trip_id"]
    before = services["search"].find_available_seats(trip_id)

    cashier = services["auth"].register_cashier("Ірина", "Шевченко", "irina", "secret123")
    seat_id = before[0]["seat_id"]
    services["tickets"].sell_ticket(seat_id, cashier.id, "Олена", "Коваль", "AA123456", "card")

    after = services["search"].find_available_seats(trip_id)
    after_ids = {seat["seat_id"] for seat in after}

    assert len(after) == len(before) - 1
    assert seat_id not in after_ids

def test_available_seat_count_in_search_decreases_after_sale(services):
    before = services["search"].search_trips("Київ", "Львів", TOMORROW)[0]["available_seats"]

    cashier = services["auth"].register_cashier("Ірина", "Шевченко", "irina", "secret123")
    seat_id = services["search"].find_available_seats(
        services["search"].search_trips("Київ", "Львів", TOMORROW)[0]["trip_id"]
    )[0]["seat_id"]
    services["tickets"].sell_ticket(seat_id, cashier.id, "Олена", "Коваль", "AA123456", "cash")

    after = services["search"].search_trips("Київ", "Львів", TOMORROW)[0]["available_seats"]

    assert after == before - 1

def test_seat_blocked_by_reservation_cannot_be_sold(services, test_db):
    trip_id = services["search"].search_trips("Київ", "Львів", TOMORROW)[0]["trip_id"]
    seat_id = services["search"].find_available_seats(trip_id)[0]["seat_id"]
    assert block_seat(seat_id, test_db) is True

    cashier = services["auth"].register_cashier("Ірина", "Шевченко", "irina", "secret123")

    with pytest.raises(SeatUnavailableError):
        services["tickets"].sell_ticket(seat_id, cashier.id, "Олена", "Коваль", "AA123456", "cash")

def test_second_cashier_cannot_sell_already_sold_seat(services):
    trip_id = services["search"].search_trips("Київ", "Львів", TOMORROW)[0]["trip_id"]
    seat_id = services["search"].find_available_seats(trip_id)[0]["seat_id"]

    first = services["auth"].register_cashier("Ірина", "Шевченко", "irina", "secret123")
    second = services["auth"].register_cashier("Олег", "Бондар", "oleh", "pass456")

    services["tickets"].sell_ticket(seat_id, first.id, "Олена", "Коваль", "AA123456", "cash")

    with pytest.raises(SeatUnavailableError):
        services["tickets"].sell_ticket(seat_id, second.id, "Петро", "Гриценко", "BB654321", "cash")