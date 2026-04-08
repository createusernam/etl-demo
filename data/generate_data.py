"""Generate sample bank transaction data for ETL demo."""

import csv
import random
import uuid
from datetime import datetime, timedelta

random.seed(42)

ACCOUNTS = [
    ("ACC001", "Ivanov Ivan", "checking", "2023-01-15", "RUS"),
    ("ACC002", "Petrova Maria", "savings", "2022-06-01", "RUS"),
    ("ACC003", "Smith John", "checking", "2023-03-20", "GBR"),
    ("ACC004", "Mueller Hans", "business", "2021-11-10", "DEU"),
    ("ACC005", "Kozlov Dmitry", "checking", "2024-01-05", "RUS"),
    ("ACC006", "Johnson Emily", "savings", "2023-07-22", "USA"),
    ("ACC007", "Tanaka Yuki", "business", "2022-09-15", "JPN"),
    ("ACC008", "Garcia Carlos", "checking", "2023-12-01", "ESP"),
]

CATEGORIES = [
    "groceries", "utilities", "salary", "rent", "entertainment",
    "transport", "healthcare", "dining", "shopping", "transfer",
]

MERCHANTS = [
    "Pyaterochka", "Electricity Co", "Employer LLC", "Landlord",
    "Netflix", "Metro Card", "Pharmacy Plus", "Restaurant X",
    "Ozon", "Bank Transfer", None, None,  # some nulls for testing
]

START_DATE = datetime(2025, 1, 1)
END_DATE = datetime(2025, 12, 31)


def random_date():
    delta = (END_DATE - START_DATE).days
    return START_DATE + timedelta(days=random.randint(0, delta))


def generate_transactions(n=500):
    rows = []
    for _ in range(n):
        acc = random.choice(ACCOUNTS)
        tx_type = random.choices(["credit", "debit"], weights=[0.3, 0.7])[0]
        amount = round(random.uniform(10, 50000), 2) if tx_type == "debit" else round(random.uniform(1000, 200000), 2)
        cat = random.choice(CATEGORIES)
        merchant = random.choice(MERCHANTS)

        rows.append({
            "transaction_id": str(uuid.uuid4()),
            "account_id": acc[0],
            "transaction_date": random_date().isoformat(),
            "amount": amount,
            "currency": random.choice(["RUB", "rub", "USD", "EUR"]),  # mixed case for cleaning demo
            "transaction_type": tx_type,
            "category": cat if random.random() > 0.05 else "",  # 5% empty for cleaning
            "merchant_name": merchant or "",
            "country_code": acc[4],
        })

    # Add a few duplicates for dedup demo
    for dup in rows[:3]:
        rows.append(dup.copy())

    random.shuffle(rows)
    return rows


def write_csv(filename, rows, fieldnames):
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Written {len(rows)} rows to {filename}")


if __name__ == "__main__":
    # Transactions
    tx_rows = generate_transactions(500)
    write_csv(
        "data/transactions.csv",
        tx_rows,
        ["transaction_id", "account_id", "transaction_date", "amount",
         "currency", "transaction_type", "category", "merchant_name", "country_code"],
    )

    # Accounts
    acc_rows = [
        {"account_id": a[0], "customer_name": a[1], "account_type": a[2],
         "open_date": a[3], "country_code": a[4]}
        for a in ACCOUNTS
    ]
    write_csv(
        "data/accounts.csv",
        acc_rows,
        ["account_id", "customer_name", "account_type", "open_date", "country_code"],
    )
