import csv
import math

from pathlib import Path
from time import perf_counter
from statistics import mean
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import httpx
import pytest

from app.database import get_connection

BASE_URL = "http://127.0.0.1:8000"
RESULTS_PATH = Path(__file__).resolve().parent.parent / "results" / "load_testing.csv"

def get_search_params():
    with get_connection() as connection:
        trip = connection.execute("SELECT departure_station, arrival_station, departure_time FROM trips ORDER BY id LIMIT 1").fetchone()

    return {
        "departure_station": trip["departure_station"],
        "arrival_station": trip["arrival_station"],
        "travel_date": trip["departure_time"][:10],
        "carriage_type": "coupe"
    }

def run_load_test(user_count, requests_per_user):
    params = get_search_params()
    barrier = Barrier(user_count, timeout=30)

    def simulate_user():
        response_times = []
        successful_requests = 0

        with httpx.Client(base_url=BASE_URL, timeout=10) as client:
            barrier.wait()

            for _ in range(requests_per_user):
                start = perf_counter()

                try:
                    response = client.get("/trips", params=params)

                    if response.status_code == 200 and response.json():
                        successful_requests += 1

                except (httpx.RequestError, ValueError):
                    pass

                response_times.append(perf_counter() - start)

        return response_times, successful_requests

    start = perf_counter()

    with ThreadPoolExecutor(max_workers=user_count) as executor:
        futures = [executor.submit(simulate_user) for _ in range(user_count)]
        results = [future.result() for future in futures]

    total_time = perf_counter() - start

    response_times = []
    successful_requests = 0

    for times, success_count in results:
        response_times.extend(times)
        successful_requests += success_count

    total_requests = user_count * requests_per_user

    sorted_times = sorted(response_times)
    p95_index = math.ceil(len(sorted_times) * 0.95) - 1
    p95 = sorted_times[p95_index]

    return {
        "users": user_count,
        "requests": total_requests,
        "successful": successful_requests,
        "failed": total_requests - successful_requests,
        "avg_ms": round(mean(response_times) * 1000, 3),
        "min_ms": round(min(response_times) * 1000, 3),
        "max_ms": round(max(response_times) * 1000, 3),
        "p95_ms": round(p95 * 1000, 3),
        "rps": round(total_requests / total_time, 3),
        "success_rate": round(successful_requests / total_requests * 100, 2),
        "total_time": round(total_time, 3)
    }

def save_result(result):
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)

    file_exists = RESULTS_PATH.exists() and RESULTS_PATH.stat().st_size > 0

    with open(RESULTS_PATH, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=result.keys())

        if not file_exists:
            writer.writeheader()

        writer.writerow(result)

@pytest.fixture(scope="module", autouse=True)
def prepare_load_testing():
    response = httpx.get(f"{BASE_URL}/status", timeout=5)

    assert response.status_code == 200

    RESULTS_PATH.unlink(missing_ok=True)

@pytest.mark.parametrize("user_count", [1, 5, 10, 20, 50])
def test_search_load(user_count):
    result = run_load_test(user_count, 20)

    print(f"\nUsers: {result['users']}")
    print(f"Total requests: {result['requests']}")
    print(f"Successful requests: {result['successful']}")
    print(f"Failed requests: {result['failed']}")
    print(f"Average response time: {result['avg_ms']} ms")
    print(f"Minimum response time: {result['min_ms']} ms")
    print(f"Maximum response time: {result['max_ms']} ms")
    print(f"P95: {result['p95_ms']} ms")
    print(f"Throughput: {result['rps']} RPS")
    print(f"Success rate: {result['success_rate']}%")
    print(f"Total execution time: {result['total_time']} s")

    save_result(result)

    assert result["success_rate"] == 100
    assert result["max_ms"] <= 2000