import csv
import random

random.seed(42)

COMMA_ROWS = {("STOCK01", "2020-05"), ("STOCK01", "2020-11"), ("STOCK01", "2021-06")}
RS_ROWS = {
    ("STOCK20", "2021-03"), ("STOCK22", "2022-08"), ("STOCK24", "2020-10"),
    ("STOCK26", "2023-02"), ("STOCK28", "2021-12"), ("STOCK30", "2022-05"),
}

months = [f"{year}-{month:02d}" for year in range(2020, 2025) for month in range(1, 13)]

with open("stock_report/prices.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["stock", "month", "price"])
    for number in range(1, 51):
        stock = f"STOCK{number:02d}"
        price = 2000.0 if number == 1 else random.uniform(200, 3000)
        for month in months:
            if (stock, month) in COMMA_ROWS:
                text = f"{price:,.2f}"
            elif (stock, month) in RS_ROWS:
                text = f"Rs {price:.2f}"
            else:
                text = f"{price:.2f}"
            writer.writerow([stock, month, text])
            price = price * random.uniform(0.95, 1.06)

print("wrote stock_report/prices.csv")