import csv
import random

random.seed(7)

SWAPS = {16: 14, 20: 31, 25: 8, 29: 45, 34: 22}

months = [f"{year}-{month:02d}" for year in range(2020, 2025) for month in range(1, 13)]

with open("stock_order/prices.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["stock", "month", "price"])
    for number in range(1, 51):
        stock = f"STOCK{number:02d}"
        price = random.uniform(200, 3000)
        rows = []
        for month in months:
            rows.append([stock, month, f"{price:.2f}"])
            price = price * random.uniform(0.95, 1.06)
        if number in SWAPS:
            i = SWAPS[number]
            rows[i], rows[i + 1] = rows[i + 1], rows[i]
        writer.writerows(rows)

print("wrote stock_order/prices.csv")