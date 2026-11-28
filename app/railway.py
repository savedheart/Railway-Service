from datetime import datetime
from decimal import Decimal
from enum import Enum

class SeatStatus(str, Enum):
    FREE = "free"
    BLOCKED = "blocked"
    OCCUPIED = "occupied"

class Seat:
    def __init__(self, number: int, price: Decimal, status: SeatStatus = SeatStatus.FREE):
        if number <= 0:
            raise ValueError("Seat number must be positive")

        if price <= 0:
            raise ValueError("Seat price must be positive")

        self._number = number
        self._price = price
        self._status = SeatStatus(status)

    @property
    def number(self):
        return self._number

    @property
    def price(self):
        return self._price

    @property
    def status(self):
        return self._status

    def is_available(self):
        return self._status == SeatStatus.FREE

    def block(self):
        if not self.is_available():
            return False

        self._status = SeatStatus.BLOCKED
        return True

    def occupy(self):
        if self._status != SeatStatus.BLOCKED:
            return False

        self._status = SeatStatus.OCCUPIED
        return True

    def release(self):
        self._status = SeatStatus.FREE

class Carriage:
    def __init__(self, number: int, carriage_type: str, seats: list[Seat]):
        self._number = number
        self._type = carriage_type
        self._seats = list(seats)

    @property
    def number(self):
        return self._number

    @property
    def carriage_type(self):
        return self._type

    def get_seats(self):
        return self._seats.copy()

    def get_available_seats(self):
        return [seat for seat in self._seats if seat.is_available()]

class Trip:
    def __init__(self, trip_id: int, departure_station: str, arrival_station: str, departure_time: datetime, arrival_time: datetime, carriages: list[Carriage]):
        if arrival_time <= departure_time:
            raise ValueError("Arrival time must be after departure time")

        self._id = trip_id
        self._departure_station = departure_station
        self._arrival_station = arrival_station
        self._departure_time = departure_time
        self._arrival_time = arrival_time
        self._carriages = list(carriages)

    @property
    def id(self):
        return self._id

    @property
    def departure_station(self):
        return self._departure_station

    @property
    def arrival_station(self):
        return self._arrival_station

    @property
    def departure_time(self):
        return self._departure_time

    @property
    def arrival_time(self):
        return self._arrival_time

    def get_carriages(self):
        return self._carriages.copy()

class Train:
    def __init__(self, train_id: int, number: str, name: str):
        self._id = train_id
        self._number = number
        self._name = name
        self._trips = []

    @property
    def id(self):
        return self._id

    @property
    def number(self):
        return self._number

    @property
    def name(self):
        return self._name

    def add_trip(self, trip: Trip):
        if any(existing_trip.id == trip.id for existing_trip in self._trips):
            raise ValueError("Trip already exists")

        self._trips.append(trip)

    def get_trips(self):
        return self._trips.copy()