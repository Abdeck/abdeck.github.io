import pandas as pd
import pytest

import tracker as t


@pytest.fixture
def db():
    return t.connect(":memory:")


def test_profit_and_margin(db):
    i = t.add_pair(db, "Dunk Low", 9, 100)
    t.sell_pair(db, i, "eBay", 200, 20)
    row = db.execute(t.TOTALS).fetchone()
    assert (row["sold"], row["profit"], row["margin"]) == (1, 80, 40)


def test_unsold_pairs_do_not_count(db):
    t.add_pair(db, "Dunk Low", 9, 100)
    assert db.execute(t.TOTALS).fetchone()["sold"] == 0


def test_cannot_sell_twice_or_sell_a_missing_pair(db):
    i = t.add_pair(db, "Dunk Low", 9, 100)
    t.sell_pair(db, i, "eBay", 200)
    for bad in (i, 999):
        with pytest.raises(ValueError):
            t.sell_pair(db, bad, "eBay", 300)


def test_platforms_are_ranked_by_profit(db):
    for platform, price in (("eBay", 150), ("StockX", 300)):
        t.sell_pair(db, t.add_pair(db, "Dunk Low", 9, 100), platform, price)
    assert [r["platform"] for r in db.execute(t.BY_PLATFORM)] == ["StockX", "eBay"]


def test_import_cleans_messy_rows(db, tmp_path):
    f = tmp_path / "messy.csv"
    row = " Dunk Low ,9,$100,2025-03-01,stockx,\"$1,200\",,2025-03-09\n"
    f.write_text("model,size,cost,bought_on,platform,price,fees,sold_on\n" + row + row + "Samba,8,90,2025-04-01,,,,\n")
    assert t.import_csv(db, f) == 2  # same row twice, only one should stay
    a, b = db.execute("SELECT * FROM pairs ORDER BY id").fetchall()
    assert (a["model"], a["platform"], a["price"], a["fees"]) == ("Dunk Low", "StockX", 1200, 0)
    assert b["sold_on"] is None and b["price"] is None


def test_months_add_up_to_the_total(db):
    for day in ("2025-03-01", "2025-03-20", "2025-04-02"):
        t.sell_pair(db, t.add_pair(db, "Dunk Low", 9, 100), "eBay", 130, 5, day)
    months = t.by_month(db)
    assert months.to_dict() == {"2025-03": 50, "2025-04": 25}
    assert months.sum() == db.execute(t.TOTALS).fetchone()["profit"]


def test_quotes_in_a_name_are_stored_as_text(db):
    name = "x'); DROP TABLE pairs; --"
    t.add_pair(db, name, 9, 100)
    assert db.execute("SELECT model FROM pairs").fetchone()["model"] == name
