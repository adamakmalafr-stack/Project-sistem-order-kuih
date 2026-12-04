"""Sistem Order Kuih - Raya cookie order system.

Customer side: multi-item order form with allergen info, Semenanjung/Borneo
delivery zones, and a payment step (debit card or DuitNow QR example).
Seller side: dashboard that groups orders by cookie type for ingredient planning.
"""
import secrets
import sqlite3
from pathlib import Path

from flask import Flask, g, redirect, render_template, request, session, url_for

DB_PATH = Path(__file__).parent / "orders.db"

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

# Menu: name -> (price RM per container, description, allergens).
# Sellers can edit this list. Descriptions show on the customer page.
PRODUCTS = {
    "Kuih Raya Almond London": (
        25.00,
        "Kuih coklat membulat dengan isi almond penuh, disalut coklat dan serbuk gula. / Round chocolate treat with a whole almond centre, coated in chocolate and dusted with icing sugar.",
        "Kacang tree (almond), susu / dairy, gluten (wheat), telur / egg",
    ),
    "Chocolate Chip Cookies": (
        18.00,
        "Kuih rangup dengan cip coklat pekat dalam setiap suapan. / Crispy-edged cookies loaded with chocolate chips in every bite.",
        "Gluten (wheat), susu / dairy, telur / egg, kacang soya / soy (chocolate)",
    ),
    "Pineapple Tarts (Nanas Golok)": (
        22.00,
        "Pastry lembut berinti serat nanas masak sendiri. / Melt-in-the-mouth pastry rolls filled with homemade pineapple jam.",
        "Gluten (wheat), telur / egg, susu / dairy (mentega / butter)",
    ),
    "Semperit": (
        15.00,
        "Kuih lembut tradisional berasaskan tepung jagung, cair dalam mulut. / Traditional cornflour-based cookies, soft and melt-in-the-mouth.",
        "Gluten (wheat), telur / egg, susu / dairy",
    ),
    "Kuih Sugee": (
        16.00,
        "Kuih kering berasaskan gandum suji dengan kacang di atasnya. / Nutty semolina cookies topped with an almond.",
        "Gluten (wheat), kacang tree (almond), telur / egg, susu / dairy",
    ),
}

# Delivery fees by zone (hackathon values, not real-world rates).
DELIVERY_FEES = {"semenanjung": 5.00, "borneo": 10.00}

PICKUP_ADDRESS = "No. 12, Jalan Mawar 3, Taman Raya Indah, 43000 Kajang, Selangor"

PAYMENT_METHODS = {"card": "Kad Debit / Debit Card", "duitnow": "DuitNow QR"}

ORDER_STATUSES = ["baru", "paid", "baking", "ready"]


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
                method TEXT NOT NULL,          -- 'pickup' / 'delivery'
                zone TEXT,                     -- 'semenanjung' / 'borneo'
                address TEXT,
                postcode TEXT,
                payment_method TEXT,           -- 'card' / 'duitnow'
                payment_status TEXT DEFAULT 'pending',
                status TEXT DEFAULT 'baru',    -- baru/paid/baking/ready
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


def parse_order_form(form):
    """Return (items, errors) from submitted form data."""
    errors = []
    items = []
    for product_name, (price, _, _) in PRODUCTS.items():
        qty = form.get(f"qty_{product_name}", "0").strip()
        if qty and qty.isdigit() and int(qty) > 0:
            items.append((product_name, int(qty), price))
    if not items:
        errors.append("Pilih sekurang-kurangnya satu kuih / "
                      "Select at least one cookie with a quantity.")
    return items, errors


def validate_details(form):
    errors = []
    name = form.get("name", "").strip()
    phone = form.get("phone", "").strip()
    method = form.get("method", "pickup")
    zone = form.get("zone", "")
    address = form.get("address", "").strip()
    postcode = form.get("postcode", "").strip()

    if not name:
        errors.append("Nama diperlukan / Name is required.")
    if not phone:
        errors.append("No. telefon diperlukan / Phone number is required.")
    if method == "delivery":
        if zone not in DELIVERY_FEES:
            errors.append("Pilih zon penghantaran / Choose a delivery zone.")
        if not address or not postcode:
            errors.append("Alamat penuh dan poskod diperlukan untuk penghantaran / "
                          "Full address and postcode are required for delivery.")
    return {
        "name": name, "phone": phone, "method": method, "zone": zone,
        "address": address, "postcode": postcode,
    }, errors


@app.route("/")
def order_form():
    products = [
        {"name": n, "price": p, "desc": d, "allergens": a}
        for n, (p, d, a) in PRODUCTS.items()
    ]
    return render_template("order_form.html", products=products,
                           fees=DELIVERY_FEES, pickup_address=PICKUP_ADDRESS)


@app.route("/details", methods=["POST"])
def order_details():
    """Step 2: validate items, collect customer details, save draft in session."""
    items, errors = parse_order_form(request.form)
    details, more_errors = validate_details(request.form)
    errors += more_errors
    if errors:
        products = [
            {"name": n, "price": p, "desc": d, "allergens": a}
            for n, (p, d, a) in PRODUCTS.items()
        ]
        return render_template("order_form.html", products=products,
                               fees=DELIVERY_FEES, pickup_address=PICKUP_ADDRESS,
                               errors=errors, form=request.form), 400

    fee = DELIVERY_FEES.get(details["zone"], 0.00) if details["method"] == "delivery" else 0.00
    subtotal = sum(q * p for _, q, p in items)
    total = subtotal + fee

    session["draft_order"] = {
        "items": [{"product": p, "qty": q, "unit_price": u} for p, q, u in items],
        "details": details,
        "subtotal": subtotal,
        "fee": fee,
        "total": total,
    }
    return render_template("details_summary.html", draft=session["draft_order"],
                           pickup_address=PICKUP_ADDRESS)


@app.route("/payment", methods=["POST"])
def payment():
    draft = session.get("draft_order")
    if draft is None:
        return redirect(url_for("order_form"))
    return render_template("payment.html", draft=draft,
                           methods=PAYMENT_METHODS)


@app.route("/pay", methods=["POST"])
def pay():
    draft = session.get("draft_order")
    if draft is None:
        return redirect(url_for("order_form"))
    payment_method = request.form.get("payment_method", "duitnow")
    if payment_method not in PAYMENT_METHODS:
        payment_method = "duitnow"

    d = draft["details"]
    db = get_db()
    cur = db.execute(
        "INSERT INTO orders (customer_name, phone, method, zone, address, postcode,"
        " payment_method, payment_status, total)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (d["name"], d["phone"], d["method"], d["zone"] or None,
         d["address"] or None, d["postcode"] or None,
         payment_method, "paid", draft["total"]),
    )
    order_id = cur.lastrowid
    db.executemany(
        "INSERT INTO order_items (order_id, product, quantity, unit_price)"
        " VALUES (?, ?, ?, ?)",
        [(order_id, i["product"], i["qty"], i["unit_price"]) for i in draft["items"]],
    )
    db.commit()
    session.pop("draft_order", None)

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
    return render_template("confirmation.html", order=order, items=items)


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
                           statuses=ORDER_STATUSES,
                           grand_total=grand_total,
                           delivery_count=delivery_count)


@app.route("/dashboard/status/<int:order_id>", methods=["POST"])
def update_status(order_id):
    status = request.form.get("status", "")
    if status in ORDER_STATUSES:
        db = get_db()
        db.execute("UPDATE orders SET status = ? WHERE id = ?",
                   (status, order_id))
        db.commit()
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=True)
