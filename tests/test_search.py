import sqlite3

from datetime import date, timedelta

import pytest

from app.database import get_connection, block_seat, release_seat

def test_database_connection(test_db):
    with get_connection(test_db) as connection:
        result = connection.execute("SELECT 1").fetchone()

    assert result[0] == 1

def test_database_seed(test_db):
    with get_connection(test_db) as connection:
        assert connection.execute("SELECT COUNT(*) FROM trains").fetchone()[0] == 3
        assert connection.execute("SELECT COUNT(*) FROM trips").fetchone()[0] == 4
        assert connection.execute("SELECT COUNT(*) FROM carriages").fetchone()[0] == 12
        assert connection.execute("SELECT COUNT(*) FROM seats").fetchone()[0] == 432

def test_search_existing_trip(search_service):
    travel_date = (date.today() + timedelta(days=1)).isoformat()

    trips = search_service.search_trips("Київ", "Львів", travel_date)

    assert len(trips) == 1
    assert trips[0]["trip_id"] == 1
    assert trips[0]["available_seats"] == 108
    assert trips[0]["min_price"] == 35000

def test_search_nonexistent_trip(search_service):
    travel_date = (date.today() + timedelta(days=1)).isoformat()

    trips = search_service.search_trips("Київ", "Харків", travel_date)

    assert trips == []

def test_search_by_date(search_service):
    first_date = (date.today() + timedelta(days=1)).isoformat()
    second_date = (date.today() + timedelta(days=2)).isoformat()

    first_trips = search_service.search_trips("Київ", "Львів", first_date)
    second_trips = search_service.search_trips("Київ", "Львів", second_date)

    assert len(first_trips) == 1
    assert len(second_trips) == 1
    assert first_trips[0]["trip_id"] == 1
    assert second_trips[0]["trip_id"] == 2

def test_search_by_carriage_type(search_service):
    travel_date = (date.today() + timedelta(days=1)).isoformat()

    trips = search_service.search_trips("Київ", "Львів", travel_date, "coupe")

    assert len(trips) == 1
    assert trips[0]["available_seats"] == 36
    assert trips[0]["min_price"] == 65000

def test_available_seats(search_service):
    seats = search_service.find_available_seats(1)

    assert len(seats) == 108
    assert all(seat["status"] == "free" for seat in seats)

def test_available_seats_by_type(search_service):
    seats = search_service.find_available_seats(1, "platzkart")

    assert len(seats) == 54
    assert all(seat["carriage_type"] == "platzkart" for seat in seats)

def test_blocked_seat_not_available(test_db, search_service):
    assert block_seat(1, test_db)

    seats = search_service.find_available_seats(1, "coupe")

    assert len(seats) == 35
    assert all(seat["seat_id"] != 1 for seat in seats)

def test_released_seat_available(test_db, search_service):
    assert block_seat(1, test_db)
    assert release_seat(1, test_db)

    seats = search_service.find_available_seats(1, "coupe")

    assert len(seats) == 36
    assert any(seat["seat_id"] == 1 for seat in seats)

def test_database_foreign_key(test_db):
    with pytest.raises(sqlite3.IntegrityError):
        with get_connection(test_db) as connection:
            connection.execute("INSERT INTO carriages (trip_id, number, type) VALUES (?, ?, ?)", (9999, 1, "coupe"))

def test_database_rollback(test_db):
    with pytest.raises(RuntimeError):
        with get_connection(test_db) as connection:
            connection.execute("UPDATE seats SET status = 'blocked' WHERE id = ?", (1,))

            raise RuntimeError("Transaction failed")

    with get_connection(test_db) as connection:
        seat = connection.execute("SELECT status FROM seats WHERE id = ?", (1,)).fetchone()

    assert seat["status"] == "free"