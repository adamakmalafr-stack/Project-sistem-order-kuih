"""Sistem Order Kuih - Raya cookie order system.

Customer side: submit an order with multiple cookie items, pickup or delivery.
Seller side: dashboard that groups orders by cookie type for ingredient planning.
"""
import sqlite3
from pathlib import Path

from flask import Flask, g, redirect, render_template, request, url_for

DB_PATH = Path(__file__).parent / "orders.db"

app = Flask(__name__)

# Menu: sellers can edit this list. Prices are in RM per container.
PRODUCTS = {
    "Kuih Raya Almond London": 25.00,
    "Chocolate Chip Cookies": 18.00,
    "Pineapple Tarts (Nanas Golok)": 22.00,
    "Semperit": 15.00,
    "Kuih Sugee": 16.00,
}

DELIVERY_FEE = 8.00


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                method TEXT NOT NULL,          -- 'pickup' or 'delivery'
                address TEXT,
                postcode TEXT,
                total REAL NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        g.db.execute(
            """
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL REFERENCES orders(id),
                product TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL
            )
            """
        )
        g.db.commit()
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.route("/")
def order_form():
    products = [{"name": n, "price": p} for n, p in PRODUCTS.items()]
    return render_template("order_form.html", products=products,
                           delivery_fee=DELIVERY_FEE)


@app.route("/submit", methods=["POST"])
def submit_order():
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    method = request.form.get("method", "pickup")
    address = request.form.get("address", "").strip()
    postcode = request.form.get("postcode", "").strip()

    errors = []
    if not name:
        errors.append("Nama diperlukan / Name is required.")
    if not phone:
        errors.append("No. telefon diperlukan / Phone number is required.")
    if method == "delivery" and (not address or not postcode):
        errors.append("Alamat penuh dan poskod diperlukan untuk penghantaran / "
                      "Full address and postcode are required for delivery.")

    items = []
    for product_name in PRODUCTS:
        qty = request.form.get(f"qty_{product_name}", "0").strip()
        if qty and qty.isdigit() and int(qty) > 0:
            items.append((product_name, int(qty), PRODUCTS[product_name]))
    if not items:
        errors.append("Pilih sekurang-kurangnya satu kuih / "
                      "Select at least one cookie with a quantity.")

    if errors:
        products = [{"name": n, "price": p} for n, p in PRODUCTS.items()]
        return render_template("order_form.html", products=products,
                               delivery_fee=DELIVERY_FEE, errors=errors,
                               form=request.form), 400

    subtotal = sum(q * p for _, q, p in items)
    total = subtotal + (DELIVERY_FEE if method == "delivery" else 0)

    db = get_db()
    cur = db.execute(
        "INSERT INTO orders (customer_name, phone, method, address, postcode, total)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (name, phone, method, address or None, postcode or None, total),
    )
    order_id = cur.lastrowid
    db.executemany(
        "INSERT INTO order_items (order_id, product, quantity, unit_price)"
        " VALUES (?, ?, ?, ?)",
        [(order_id, p, q, u) for p, q, u in items],
    )
    db.commit()

    return redirect(url_for("order_confirmation", order_id=order_id))


@app.route("/order/<int:order_id>")
def order_confirmation(order_id):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        return "Order not found", 404
    items = db.execute(
        "SELECT * FROM order_items WHERE order_id = ?", (order_id,)
    ).fetchall()
    return render_template("confirmation.html", order=order, items=items,
                           delivery_fee=DELIVERY_FEE)


@app.route("/dashboard")
def dashboard():
    db = get_db()
    orders = db.execute(
        "SELECT * FROM orders ORDER BY created_at DESC, id DESC"
    ).fetchall()
    items = db.execute(
        """SELECT product, SUM(quantity) AS total_qty, COUNT(*) AS order_count
           FROM order_items GROUP BY product ORDER BY total_qty DESC"""
    ).fetchall()
    all_items = db.execute("SELECT * FROM order_items").fetchall()
    items_by_order = {}
    for it in all_items:
        items_by_order.setdefault(it["order_id"], []).append(it)
    grand_total = sum(o["total"] for o in orders)
    delivery_count = sum(1 for o in orders if o["method"] == "delivery")
    return render_template("dashboard.html", orders=orders, items=items,
                           items_by_order=items_by_order,
                           grand_total=grand_total,
                           delivery_count=delivery_count)


if __name__ == "__main__":
    app.run(debug=True)
