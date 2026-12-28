# NetSecure Store

A Flask and SQLite university demo built from the supplied SQL Server catalog and sample orders.

## Run on Ubuntu

From this directory, with Python 3 and its venv package installed

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
gunicorn --preload --bind 127.0.0.1:5000 app:app
```

Open http://127.0.0.1:5000 in your browser.

The app creates `store.sqlite3` on first run. Set `NETSECURE_DB` to use a different database path.

## Features

- Catalog with category filters, search and product details
- Browser cart and simulated checkout
- Order receipts and inventory updates
- Reports for revenue, orders, best sellers and low stock

This is a newly built local demo. It does not implement the original template's account login or real payments. The supplied SQL Server scripts remain separate and unchanged.

## Docker Compose

```bash
docker compose up --build -d
docker compose ps
```

Open http://127.0.0.1:8080. Data persists in the named `store-data` volume.
Use `docker compose down` to stop the service.

## CI and delivery

The GitHub Actions workflow runs functional tests and builds and checks the
Compose service on pull requests and pushes to main. On main it also uploads
the built Docker image as a workflow artifact for seven days.
Cloud deployment is not configured.

Run the functional tests locally with `python -m unittest discover -s tests -v`.
