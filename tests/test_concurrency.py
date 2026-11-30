from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from app.database import get_connection, block_seat, release_seat

@pytest.mark.parametrize("cashier_count", [2, 5, 10, 20])
def test_concurrent_seat_blocking(test_db, cashier_count):
    barrier = Barrier(cashier_count, timeout=10)

    def reserve_seat():
        barrier.wait()
        return block_seat(1, test_db)

    with ThreadPoolExecutor(max_workers=cashier_count) as executor:
        futures = [executor.submit(reserve_seat) for _ in range(cashier_count)]
        results = [future.result() for future in futures]

    assert results.count(True) == 1
    assert results.count(False) == cashier_count - 1

    with get_connection(test_db) as connection:
        seat = connection.execute("SELECT status FROM seats WHERE id = ?", (1,)).fetchone()

    assert seat["status"] == "blocked"

def test_concurrent_different_seats(test_db):
    seat_ids = [1, 2, 3, 4, 5]
    barrier = Barrier(len(seat_ids), timeout=10)

    def reserve_seat(seat_id):
        barrier.wait()
        return block_seat(seat_id, test_db)

    with ThreadPoolExecutor(max_workers=len(seat_ids)) as executor:
        results = list(executor.map(reserve_seat, seat_ids))

    assert all(results)

    with get_connection(test_db) as connection:
        count = connection.execute("SELECT COUNT(*) FROM seats WHERE status = 'blocked'").fetchone()[0]

    assert count == len(seat_ids)

def test_concurrent_seat_release(test_db):
    assert block_seat(1, test_db)

    cashier_count = 5
    barrier = Barrier(cashier_count, timeout=10)

    def cancel_reservation():
        barrier.wait()
        return release_seat(1, test_db)

    with ThreadPoolExecutor(max_workers=cashier_count) as executor:
        futures = [executor.submit(cancel_reservation) for _ in range(cashier_count)]
        results = [future.result() for future in futures]

    assert results.count(True) == 1
    assert results.count(False) == cashier_count - 1

    with get_connection(test_db) as connection:
        seat = connection.execute("SELECT status FROM seats WHERE id = ?", (1,)).fetchone()

    assert seat["status"] == "free"