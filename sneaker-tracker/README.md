# sneaker tracker

Keeps track of the sneakers I buy and resell, and tells me if I'm actually making money.

I made the first one in October 2025 when I was reselling. This is a rebuild from December 2026, and I used AI (Claude) to help build it.

You can try it here: https://abdeck.github.io/sneaker-tracker/ (the sales are made up, not my real ones)

## running it

```
pip install -r requirements.txt
python tracker.py import sample_sales.csv
python tracker.py report
```

To see the web page on your computer:

```
python tracker.py export
python -m http.server
```

then go to http://localhost:8000

## how it works

Every pair is one row in a SQLite database. If it hasn't sold yet, the sale part is just empty.

Profit is what it sold for, minus the platform's fees, minus what I paid. Margin is profit divided by the sale price. SQL does that math, overall and for each platform.

Spreadsheets are usually messy, so pandas cleans them up on the way in (random spaces, dollar signs, the same row twice). It also adds up the profit for each month.

The web page is plain JavaScript. It reads `data.json` and lets you filter and sort the pairs.

## tests

There's 7, run them with `python -m pytest`
