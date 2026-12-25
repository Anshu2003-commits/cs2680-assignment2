import csv

def monthly_changes(path):
    last_price = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            stock, month = row['stock'], row['month']
            try:
                price = float(row["price"])
            except ValueError:
                print(f"WARNING: skipped {stock} {month}, cannot read price {row['price']!r}")
                continue
            if stock in last_price:
                change = (price - last_price[stock])/last_price[stock] *100
                print(f"{stock} {month} {change:+.2f}%")
            last_price[stock] = price

if __name__ == "__main__":
    monthly_changes("prices.csv")
    print("Report complete")