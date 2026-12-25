"""Sneaker inventory and profit tracker.

    python tracker.py import sample_sales.csv     load a spreadsheet of pairs
    python tracker.py add "Jordan 4 Bred" 10 285  log a pair I bought
    python tracker.py sell 12 StockX 340 34       log a sale (id, platform, price, fees)
    python tracker.py report                      print profit and margins
    python tracker.py export                      write data.json for the web page
"""
import argparse
import json
import sqlite3
from datetime import date

import pandas as pd

TABLE = """
CREATE TABLE IF NOT EXISTS pairs (
    id        INTEGER PRIMARY KEY,
    model     TEXT NOT NULL,
    size      REAL NOT NULL,
    cost      REAL NOT NULL CHECK (cost >= 0),
    bought_on TEXT NOT NULL,
    platform  TEXT,              -- these four stay empty until the pair sells
    price     REAL,
    fees      REAL,
    sold_on   TEXT
)"""

# Profit = what the buyer paid, minus platform fees, minus what I paid.
# Margin = profit as a percentage of the sale price.
TOTALS = """
SELECT COUNT(*)                                                    AS sold,
       ROUND(SUM(price), 2)                                        AS revenue,
       ROUND(SUM(price - fees - cost), 2)                          AS profit,
       ROUND(100.0 * SUM(price - fees - cost) / SUM(price), 1)     AS margin
FROM pairs WHERE sold_on IS NOT NULL"""

BY_PLATFORM = """
SELECT platform,
       COUNT(*)                                                    AS sold,
       ROUND(SUM(price - fees - cost), 2)                          AS profit,
       ROUND(100.0 * SUM(price - fees - cost) / SUM(price), 1)     AS margin
FROM pairs WHERE sold_on IS NOT NULL
GROUP BY platform ORDER BY profit DESC"""

COLUMNS = ["model", "size", "cost", "bought_on", "platform", "price", "fees", "sold_on"]


def connect(path="sneakers.db"):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row  # lets me write row["profit"] instead of row[2]
    db.execute(TABLE)
    return db


def add_pair(db, model, size, cost, bought_on=None):
    # The ? marks keep user input separate from the SQL, which prevents SQL injection.
    with db:
        cur = db.execute(
            "INSERT INTO pairs (model, size, cost, bought_on) VALUES (?, ?, ?, ?)",
            (model, size, cost, bought_on or date.today().isoformat()),
        )
    return cur.lastrowid


def sell_pair(db, pair_id, platform, price, fees=0, sold_on=None):
    with db:
        cur = db.execute(
            "UPDATE pairs SET platform = ?, price = ?, fees = ?, sold_on = ? "
            "WHERE id = ? AND sold_on IS NULL",
            (platform, price, fees, sold_on or date.today().isoformat(), pair_id),
        )
    if cur.rowcount == 0:
        raise ValueError(f"Pair {pair_id} doesn't exist or is already sold")


def clean(df):
    """Fix the usual spreadsheet mess: extra spaces, $ signs, mixed capitals, repeated rows."""
    df = df.copy()
    df["model"] = df["model"].str.strip()
    df["platform"] = df["platform"].str.strip().replace(
        {"stockx": "StockX", "ebay": "eBay", "facebook": "Facebook", "fbm": "Facebook"}
    )
    for col in ["cost", "price", "fees"]:
        df[col] = pd.to_numeric(df[col].str.replace(r"[$,\s]", "", regex=True))
    df["size"] = pd.to_numeric(df["size"])
    for col in ["bought_on", "sold_on"]:
        df[col] = pd.to_datetime(df[col]).dt.strftime("%Y-%m-%d")
    df.loc[df["sold_on"].notna() & df["fees"].isna(), "fees"] = 0
    return df.drop_duplicates()[COLUMNS]


def import_csv(db, path):
    df = clean(pd.read_csv(path, dtype=str))
    rows = df.astype(object).where(df.notna(), None)  # SQLite wants None, not NaN
    with db:
        db.executemany(
            f"INSERT INTO pairs ({', '.join(COLUMNS)}) VALUES ({', '.join('?' * len(COLUMNS))})",
            rows.itertuples(index=False, name=None),
        )
    return len(df)


def by_month(db):
    """Profit per month, using pandas."""
    df = pd.read_sql("SELECT * FROM pairs WHERE sold_on IS NOT NULL", db)
    df["profit"] = df["price"] - df["fees"] - df["cost"]
    df["month"] = df["sold_on"].str[:7]
    return df.groupby("month")["profit"].sum().round(2)


def export(db, path="data.json"):
    data = {
        "totals": dict(db.execute(TOTALS).fetchone()),
        "platforms": [dict(r) for r in db.execute(BY_PLATFORM)],
        "months": [{"month": m, "profit": float(p)} for m, p in by_month(db).items()],
        "pairs": [dict(r) for r in db.execute("SELECT * FROM pairs ORDER BY bought_on DESC")],
    }
    with open(path, "w") as f:
        json.dump(data, f, indent=1)


def report(db):
    t = db.execute(TOTALS).fetchone()
    if not t["sold"]:
        return print("Nothing sold yet.")
    print(f"{t['sold']} pairs sold, ${t['profit']:,.2f} profit, {t['margin']}% margin\n")
    for r in db.execute(BY_PLATFORM):
        print(f"{r['platform']:<10}{r['sold']:>4} sold  ${r['profit']:>9,.2f}  {r['margin']:>5}%")
    print()
    for month, profit in by_month(db).items():
        print(f"{month}  ${profit:>9,.2f}")


def main():
    p = argparse.ArgumentParser(description="Sneaker inventory and profit tracker")
    p.add_argument("--db", default="sneakers.db")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("import"); c.add_argument("csv")
    c = sub.add_parser("add"); c.add_argument("model"); c.add_argument("size", type=float); c.add_argument("cost", type=float)
    c = sub.add_parser("sell"); c.add_argument("id", type=int); c.add_argument("platform"); c.add_argument("price", type=float); c.add_argument("fees", type=float, nargs="?", default=0)
    sub.add_parser("report"); sub.add_parser("export")
    a = p.parse_args()
    db = connect(a.db)
    if a.cmd == "import":
        print(f"Imported {import_csv(db, a.csv)} pairs")
    elif a.cmd == "add":
        print(f"Added pair {add_pair(db, a.model, a.size, a.cost)}")
    elif a.cmd == "sell":
        try:
            sell_pair(db, a.id, a.platform, a.price, a.fees)
        except ValueError as e:
            raise SystemExit(str(e))
        print("Sold")
    elif a.cmd == "report":
        report(db)
    else:
        export(db)
        print("Wrote data.json")


if __name__ == "__main__":
    main()
