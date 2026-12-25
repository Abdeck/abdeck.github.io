# Sneaker tracker

Inventory and profit tracker for a sneaker resale business. I made the first version in October 2025 while I was reselling. This is a rebuild from December 2026, built with help from AI (Claude).

Demo: https://abdeck.github.io/sneaker-tracker/ (sample data, not my real sales)

## Run it

```
pip install -r requirements.txt
python tracker.py import sample_sales.csv
python tracker.py report
python tracker.py export
python -m http.server
```

Tests: `python -m pytest`

## How it works

- **SQLite** stores one row per pair. The sale columns stay empty until the pair sells.
- **SQL** calculates profit and margin, in total and per platform.
- **pandas** cleans imported spreadsheets (extra spaces, dollar signs, repeated rows) and adds up profit by month.
- **JavaScript** on the web page reads `data.json`, then filters and sorts the pairs.

Profit is the sale price minus platform fees minus what the pair cost. Margin is profit divided by sale price.
