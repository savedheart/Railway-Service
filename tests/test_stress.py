import csv

from pathlib import Path

import httpx
import pytest

from tests.test_performance import BASE_URL, get_search_params, run_load_test

RESULTS_PATH = Path(__file__).resolve().parent.parent / "results" / "stress_testing.csv"

def save_stress_result(result):
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)

    file_exists = RESULTS_PATH.exists() and RESULTS_PATH.stat().st_size > 0

    with open(RESULTS_PATH, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=result.keys())

        if not file_exists:
            writer.writeheader()

        writer.writerow(result)

@pytest.fixture(scope="module", autouse=True)
def prepare_stress_testing():
    response = httpx.get(f"{BASE_URL}/status", timeout=10)

    assert response.status_code == 200

    RESULTS_PATH.unlink(missing_ok=True)

@pytest.mark.parametrize("user_count", [100, 200, 300, 400, 500])
def test_search_stress(user_count):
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

    save_stress_result(result)

    response = httpx.get(f"{BASE_URL}/status", timeout=10)

    assert response.status_code == 200
    assert response.json()["database"] == "up"

    response = httpx.get(f"{BASE_URL}/trips", params=get_search_params(), timeout=10)

    assert response.status_code == 200
    assert response.json()