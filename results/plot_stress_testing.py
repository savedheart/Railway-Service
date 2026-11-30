import csv
import matplotlib.pyplot as plt

from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parent
STRESS_PATH = RESULTS_DIR / "stress_testing.csv"
LOAD_PATH = RESULTS_DIR / "load_testing.csv"

with open(STRESS_PATH, encoding="utf-8") as file:
    stress_results = list(csv.DictReader(file))

with open(LOAD_PATH, encoding="utf-8") as file:
    load_results = list(csv.DictReader(file))

users = [int(row["users"]) for row in stress_results]
avg_times = [float(row["avg_ms"]) for row in stress_results]
max_times = [float(row["max_ms"]) for row in stress_results]
p95_times = [float(row["p95_ms"]) for row in stress_results]

plt.figure(figsize=(10, 6))

plt.plot(users, avg_times, marker="o", label="Середній час")
plt.plot(users, max_times, marker="s", label="Максимальний час")
plt.plot(users, p95_times, marker="^", label="P95")
plt.axhline(y=2000, color="red", linestyle="--", label="Допустимий час")

plt.xlabel("Кількість одночасних користувачів")
plt.ylabel("Час відповіді, мс")
plt.title("Час відповіді при стресовому тестуванні")

plt.xticks(users)
plt.grid(True, alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig(RESULTS_DIR / "stress_response_time.png", dpi=300)
plt.close()

all_results = sorted(load_results + stress_results, key=lambda row: int(row["users"]))

all_users = [int(row["users"]) for row in all_results]
all_rps = [float(row["rps"]) for row in all_results]

plt.figure(figsize=(10, 6))

plt.plot(all_users, all_rps, marker="o", label="Пропускна здатність")
plt.axvline(x=50, color="gray", linestyle="--", label="Межа навантажувального тестування")

plt.xlabel("Кількість одночасних користувачів")
plt.ylabel("Пропускна здатність, RPS")
plt.title("Пропускна здатність при збільшенні навантаження")

plt.grid(True, alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig(RESULTS_DIR / "combined_throughput.png", dpi=300)
plt.close()

colors = ["green" if value <= 2000 else "red" for value in max_times]

plt.figure(figsize=(10, 6))

plt.bar(users, max_times, width=60, color=colors, alpha=0.7)
plt.axhline(y=2000, color="black", linestyle="--", label="Допустимий час")

plt.xlabel("Кількість одночасних користувачів")
plt.ylabel("Максимальний час відповіді, мс")
plt.title("Відповідність вимогам продуктивності")

plt.xticks(users)
plt.grid(True, axis="y", alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig(RESULTS_DIR / "stress_requirement.png", dpi=300)
plt.close()

print("Графіки успішно збережено")