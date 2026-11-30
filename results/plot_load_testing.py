import csv
import matplotlib.pyplot as plt

from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parent
CSV_PATH = RESULTS_DIR / "load_testing.csv"

with open(CSV_PATH, encoding="utf-8") as file:
    results = list(csv.DictReader(file))

users = [int(row["users"]) for row in results]
avg_times = [float(row["avg_ms"]) for row in results]
max_times = [float(row["max_ms"]) for row in results]
p95_times = [float(row["p95_ms"]) for row in results]
rps = [float(row["rps"]) for row in results]

plt.figure(figsize=(10, 6))

plt.plot(users, avg_times, marker="o", label="Середній час")
plt.plot(users, max_times, marker="s", label="Максимальний час")
plt.plot(users, p95_times, marker="^", label="P95")

plt.xlabel("Кількість одночасних користувачів")
plt.ylabel("Час відповіді, мс")
plt.title("Залежність часу відповіді від навантаження")

plt.xticks(users)
plt.grid(True, alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig(RESULTS_DIR / "load_response_time.png", dpi=300)
plt.close()

plt.figure(figsize=(10, 6))

plt.plot(users, rps, marker="o")

plt.xlabel("Кількість одночасних користувачів")
plt.ylabel("Пропускна здатність, RPS")
plt.title("Залежність пропускної здатності від навантаження")

plt.xticks(users)
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(RESULTS_DIR / "load_throughput.png", dpi=300)
plt.close()

plt.figure(figsize=(10, 6))

plt.plot(users, max_times, marker="o", label="Максимальний час відповіді")
plt.axhline(y=2000, color="red", linestyle="--", label="Допустимий час")

plt.xlabel("Кількість одночасних користувачів")
plt.ylabel("Час відповіді, мс")
plt.title("Перевірка відповідності вимогам продуктивності")

plt.xticks(users)
plt.ylim(0, 2200)
plt.grid(True, alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig(RESULTS_DIR / "load_requirement.png", dpi=300)
plt.close()

print("Графіки успішно збережено")