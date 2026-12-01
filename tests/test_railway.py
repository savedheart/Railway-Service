from datetime import datetime
from decimal import Decimal

import pytest

from app.railway import Seat, SeatStatus, Carriage, Trip, Train

def test_seat_creation():
    seat = Seat(1, Decimal("650.00"))

    assert seat.number == 1
    assert seat.price == Decimal("650.00")
    assert seat.status == SeatStatus.FREE
    assert seat.is_available()

def test_seat_block():
    seat = Seat(1, Decimal("650.00"))

    assert seat.block()
    assert seat.status == SeatStatus.BLOCKED
    assert not seat.is_available()

def test_seat_double_block():
    seat = Seat(1, Decimal("650.00"))

    assert seat.block()
    assert not seat.block()
    assert seat.status == SeatStatus.BLOCKED

def test_seat_occupy():
    seat = Seat(1, Decimal("650.00"))

    assert seat.block()
    assert seat.occupy()
    assert seat.status == SeatStatus.OCCUPIED
    assert not seat.is_available()

def test_occupy_free_seat():
    seat = Seat(1, Decimal("650.00"))

    assert not seat.occupy()
    assert seat.status == SeatStatus.FREE

def test_seat_release():
    seat = Seat(1, Decimal("650.00"))

    assert seat.block()
    assert seat.occupy()

    seat.release()

    assert seat.status == SeatStatus.FREE
    assert seat.is_available()

def test_invalid_seat_number():
    with pytest.raises(ValueError):
        Seat(0, Decimal("650.00"))

def test_invalid_seat_price():
    with pytest.raises(ValueError):
        Seat(1, Decimal("-100.00"))

def test_carriage_available_seats():
    seat1 = Seat(1, Decimal("650.00"))
    seat2 = Seat(2, Decimal("650.00"))
    seat3 = Seat(3, Decimal("650.00"))

    seat2.block()
    seat3.block()
    seat3.occupy()

    carriage = Carriage(1, "coupe", [seat1, seat2, seat3])

    available_seats = carriage.get_available_seats()

    assert len(carriage.get_seats()) == 3
    assert len(available_seats) == 1
    assert available_seats[0].number == 1

def test_trip_creation():
    departure = datetime(2026, 12, 1, 8, 0)
    arrival = datetime(2026, 12, 1, 14, 0)

    carriage = Carriage(1, "coupe", [Seat(1, Decimal("650.00"))])
    trip = Trip(1, "Київ", "Львів", departure, arrival, [carriage])

    assert trip.id == 1
    assert trip.departure_station == "Київ"
    assert trip.arrival_station == "Львів"
    assert trip.departure_time == departure
    assert trip.arrival_time == arrival
    assert len(trip.get_carriages()) == 1

def test_invalid_trip_time():
    departure = datetime(2026, 12, 1, 14, 0)
    arrival = datetime(2026, 12, 1, 8, 0)

    with pytest.raises(ValueError):
        Trip(1, "Київ", "Львів", departure, arrival, [])

def test_train_add_trip():
    train = Train(1, "091К", "Київ — Львів")

    departure = datetime(2026, 12, 1, 8, 0)
    arrival = datetime(2026, 12, 1, 14, 0)

    carriage = Carriage(1, "coupe", [Seat(1, Decimal("650.00"))])
    trip = Trip(1, "Київ", "Львів", departure, arrival, [carriage])

    train.add_trip(trip)

    assert train.id == 1
    assert train.number == "091К"
    assert train.name == "Київ — Львів"
    assert len(train.get_trips()) == 1
    assert train.get_trips()[0].id == 1

    with pytest.raises(ValueError):
        train.add_trip(trip)