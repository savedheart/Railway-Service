import sqlite3

from pathlib import Path
from datetime import date, timedelta
from contextlib import contextmanager

DB_PATH = Path(__file__).resolve().parent.parent / "railway.db"

@contextmanager
def get_connection(db_path=DB_PATH):
    connection = sqlite3.connect(db_path, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

def init_db(db_path=DB_PATH):
    with get_connection(db_path) as connection:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS trains (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                number TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS trips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                train_id INTEGER NOT NULL,
                departure_station TEXT NOT NULL,
                arrival_station TEXT NOT NULL,
                departure_time TEXT NOT NULL,
                arrival_time TEXT NOT NULL,
                FOREIGN KEY (train_id) REFERENCES trains(id)
            );

            CREATE TABLE IF NOT EXISTS carriages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_id INTEGER NOT NULL,
                number INTEGER NOT NULL CHECK (number > 0),
                type TEXT NOT NULL,
                UNIQUE (trip_id, number),
                FOREIGN KEY (trip_id) REFERENCES trips(id)
            );

            CREATE TABLE IF NOT EXISTS seats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                carriage_id INTEGER NOT NULL,
                number INTEGER NOT NULL CHECK (number > 0),
                status TEXT NOT NULL DEFAULT 'free'
                    CHECK (status IN ('free', 'blocked', 'occupied')),
                price INTEGER NOT NULL CHECK (price > 0),
                UNIQUE (carriage_id, number),
                FOREIGN KEY (carriage_id) REFERENCES carriages(id)
            );

            CREATE TABLE IF NOT EXISTS cashiers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS passengers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                document_number TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                passenger_id INTEGER NOT NULL,
                cashier_id INTEGER NOT NULL,
                seat_id INTEGER NOT NULL,
                price INTEGER NOT NULL CHECK (price > 0),
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active', 'cancelled')),
                sold_at TEXT NOT NULL,
                FOREIGN KEY (passenger_id) REFERENCES passengers(id),
                FOREIGN KEY (cashier_id) REFERENCES cashiers(id),
                FOREIGN KEY (seat_id) REFERENCES seats(id)
            );

            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL UNIQUE,
                amount INTEGER NOT NULL CHECK (amount > 0),
                method TEXT NOT NULL,
                paid_at TEXT NOT NULL,
                FOREIGN KEY (ticket_id) REFERENCES tickets(id)
            );

            CREATE TABLE IF NOT EXISTS refunds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL UNIQUE,
                cashier_id INTEGER NOT NULL,
                penalty INTEGER NOT NULL CHECK (penalty >= 0),
                amount INTEGER NOT NULL CHECK (amount >= 0),
                refunded_at TEXT NOT NULL,
                FOREIGN KEY (ticket_id) REFERENCES tickets(id),
                FOREIGN KEY (cashier_id) REFERENCES cashiers(id)
            );

            CREATE UNIQUE INDEX IF NOT EXISTS unique_active_ticket
                ON tickets(seat_id)
                WHERE status = 'active';

            CREATE INDEX IF NOT EXISTS idx_trips_search
                ON trips(departure_station, arrival_station, departure_time);

            CREATE INDEX IF NOT EXISTS idx_carriages_trip
                ON carriages(trip_id);

            CREATE INDEX IF NOT EXISTS idx_seats_carriage_status
                ON seats(carriage_id, status);
        """)

def seed_db(db_path=DB_PATH):
    with get_connection(db_path) as connection:
        connection.execute("BEGIN IMMEDIATE")

        count = connection.execute("SELECT COUNT(*) FROM trains").fetchone()[0]

        if count > 0:
            return

        trains = [
            (1, "091К", "Київ — Львів"),
            (2, "105К", "Київ — Одеса"),
            (3, "715Л", "Львів — Київ")
        ]

        connection.executemany("INSERT INTO trains (id, number, name) VALUES (?, ?, ?)", trains)

        first_date = (date.today() + timedelta(days=1)).isoformat()
        second_date = (date.today() + timedelta(days=2)).isoformat()

        trips = [
            (1, 1, "Київ", "Львів", f"{first_date}T08:00:00", f"{first_date}T14:00:00"),
            (2, 1, "Київ", "Львів", f"{second_date}T08:00:00", f"{second_date}T14:00:00"),
            (3, 2, "Київ", "Одеса", f"{first_date}T09:00:00", f"{first_date}T17:00:00"),
            (4, 3, "Львів", "Київ", f"{first_date}T10:00:00", f"{first_date}T16:00:00")
        ]

        connection.executemany("INSERT INTO trips (id, train_id, departure_station, arrival_station, departure_time, arrival_time) VALUES (?, ?, ?, ?, ?, ?)", trips)

        carriage_types = [
            ("coupe", 65000, 36),
            ("platzkart", 35000, 54),
            ("lux", 120000, 18)
        ]

        for trip in trips:
            trip_id = trip[0]

            for number, (carriage_type, price, seat_count) in enumerate(carriage_types, start=1):
                cursor = connection.execute("INSERT INTO carriages (trip_id, number, type) VALUES (?, ?, ?)", (trip_id, number, carriage_type))

                carriage_id = cursor.lastrowid

                seats = [
                    (carriage_id, seat_number, "free", price)
                    for seat_number in range(1, seat_count + 1)
                ]

                connection.executemany("INSERT INTO seats (carriage_id, number, status, price) VALUES (?, ?, ?, ?)", seats)

def block_seat(seat_id, db_path=DB_PATH):
    with get_connection(db_path) as connection:
        cursor = connection.execute("UPDATE seats SET status = 'blocked' WHERE id = ? AND status = 'free'", (seat_id,))
        return cursor.rowcount == 1

def release_seat(seat_id, db_path=DB_PATH):
    with get_connection(db_path) as connection:
        cursor = connection.execute("UPDATE seats SET status = 'free' WHERE id = ? AND status = 'blocked'", (seat_id,))
        return cursor.rowcount == 1

if __name__ == "__main__":
    init_db()
    seed_db()

    print("Database initialized successfully")