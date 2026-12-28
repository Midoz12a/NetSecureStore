import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get("NETSECURE_DB", ROOT / "store.sqlite3"))
app = Flask(__name__)


@contextmanager
def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


def initialize():
    catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS products(
          id INTEGER PRIMARY KEY, category_id INTEGER, name TEXT, description TEXT,
          kind TEXT, sku TEXT, price REAL, stock INTEGER, warranty INTEGER, duration INTEGER);
        CREATE TABLE IF NOT EXISTS orders(
          id INTEGER PRIMARY KEY AUTOINCREMENT, customer TEXT, created TEXT,
          shipping REAL, total REAL, status TEXT);
        CREATE TABLE IF NOT EXISTS order_items(
          order_id INTEGER, product_id INTEGER, quantity INTEGER, unit_price REAL);
        """)
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT COUNT(*) FROM products").fetchone()[0]:
            return
        db.executemany("INSERT INTO categories VALUES (:id,:name)", catalog["categories"])
        db.executemany("""INSERT INTO products VALUES
          (:id,:category_id,:name,:description,:kind,:sku,:price,:stock,:warranty,:duration)""",
          catalog["products"])
        # Fictional historical orders from the supplied SQL sample.
        customers = ["Ahmed Hassan","Mona Ali","Omar Mahmoud","Sara Adel","Youssef Tarek",
                     "Nour Khaled","Karim Fathy","Heba Samir","Mostafa Ibrahim","Laila Nasser"]
        product_ids = [1,2,3,4,5,6,7,8,9,10,13,14,17,18,20]
        products = {p["id"]: p for p in catalog["products"]}
        for i, pid in enumerate(product_ids):
            p = products[pid]
            shipping = 0 if p["kind"] == "Software" else 75
            days = [28,26,24,22,20,18,16,14,12,10,8,6,4,2,1][i]
            date = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
            cur = db.execute("INSERT INTO orders(customer,created,shipping,total,status) VALUES (?,?,?,?,?)",
                             (customers[i % 10] if i < 10 else customers[i-10], date,
                              shipping, p["price"]+shipping, "Completed"))
            db.execute("INSERT INTO order_items VALUES (?,?,?,?)", (cur.lastrowid,pid,1,p["price"]))


@app.get("/")
def home():
    category = request.args.get("category", type=int)
    search = request.args.get("q", "").strip()
    with connect() as db:
        categories = db.execute("SELECT * FROM categories ORDER BY id").fetchall()
        products = db.execute("""SELECT p.*, c.name AS category FROM products p
          JOIN categories c ON c.id=p.category_id
          WHERE (? IS NULL OR p.category_id=?) AND (p.name LIKE ? OR p.sku LIKE ?)
          ORDER BY p.id""", (category,category,"%"+search+"%","%"+search+"%")).fetchall()
    return render_template("catalog.html", products=products, categories=categories, selected=category, q=search)


@app.get("/product/<int:pid>")
def product(pid):
    with connect() as db:
        item = db.execute("""SELECT p.*, c.name AS category FROM products p
          JOIN categories c ON c.id=p.category_id WHERE p.id=?""", (pid,)).fetchone()
    if item is None:
        abort(404)
    return render_template("product.html", p=item)


@app.get("/cart")
def cart():
    return render_template("cart.html")


@app.get("/api/products")
def api_products():
    with connect() as db:
        return jsonify([dict(p) for p in db.execute("SELECT * FROM products ORDER BY id")])


@app.post("/api/orders")
def create_order():
    data = request.get_json(silent=True) or {}
    items = data.get("items")
    name = str(data.get("name", "")).strip()[:100] or "Demo customer"
    if not isinstance(items, dict) or not items or len(items) > 100:
        return jsonify(error="Your cart is empty or invalid."), 400
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        lines = []
        for key, qty in items.items():
            if not str(key).isdigit() or type(qty) is not int or qty < 1:
                return jsonify(error="Invalid quantity."), 400
            p = db.execute("SELECT * FROM products WHERE id=?", (int(key),)).fetchone()
            if p is None or qty > p["stock"]:
                return jsonify(error="An item is unavailable in that quantity."), 400
            lines.append((p,qty))
        shipping = 75 if any(p["kind"] == "Hardware" for p, _ in lines) else 0
        total = round(sum(p["price"]*qty for p,qty in lines)+shipping, 2)
        cur = db.execute("INSERT INTO orders(customer,created,shipping,total,status) VALUES (?,?,?,?,?)",
                         (name,datetime.now().isoformat(timespec="seconds"),shipping,total,"Completed"))
        oid = cur.lastrowid
        for p, qty in lines:
            db.execute("INSERT INTO order_items VALUES (?,?,?,?)", (oid,p["id"],qty,p["price"]))
            db.execute("UPDATE products SET stock=stock-? WHERE id=?", (qty,p["id"]))
    return jsonify(id=oid)


@app.get("/orders/<int:oid>")
def receipt(oid):
    with connect() as db:
        order = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
        lines = db.execute("""SELECT i.*,p.name FROM order_items i JOIN products p
          ON p.id=i.product_id WHERE i.order_id=?""", (oid,)).fetchall()
    if order is None:
        abort(404)
    return render_template("receipt.html", order=order, lines=lines)


@app.get("/reports")
def reports():
    with connect() as db:
        summary = db.execute("SELECT COUNT(*) AS count, COALESCE(SUM(total),0) AS revenue FROM orders").fetchone()
        orders = db.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
        best = db.execute("""SELECT p.name,SUM(i.quantity) AS units FROM order_items i
          JOIN products p ON p.id=i.product_id GROUP BY p.id ORDER BY units DESC,p.name LIMIT 5""").fetchall()
        low = db.execute("SELECT * FROM products WHERE stock<20 ORDER BY stock").fetchall()
    return render_template("reports.html", summary=summary, orders=orders, best=best, low=low)


initialize()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
