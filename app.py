"""Sistem Order Kuih - Raya cookie order system.

Customer side: multi-item order form with allergen info, Semenanjung/Borneo
delivery zones, and a payment step (debit card or DuitNow QR example).
Seller side: dashboard departments (revenue split, orders, deliveries,
recipes, ingredient calculator) plus a 60-day baking calendar that turns the
week's orders into next week's bake/post schedule with tickable tasks.
"""
import calendar as calmod
import re
import secrets
import shutil
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from flask import Flask, g, redirect, render_template, request, session, url_for

DB_PATH = Path(__file__).parent / "orders.db"

app = Flask(__name__)
app.secret_key = "sistem-order-kuih-demo-secret-key-2026"


@app.template_filter("regex_replace")
def regex_replace(value, pattern, replacement):
    return re.sub(pattern, replacement, str(value))


def dashboard_authed():
    """True if the current session passed the dashboard PIN gate."""
    return session.get("dashboard_authed") is True


@app.route("/dashboard/login", methods=["GET", "POST"])
def dashboard_login():
    error = ""
    if request.method == "POST":
        if request.form.get("pin", "").strip() == DASHBOARD_PIN:
            session["dashboard_authed"] = True
            return redirect(url_for("dashboard"))
        error = "Incorrect PIN. Try again."
    return render_template("dashboard_login.html", error=error)


@app.route("/dashboard/logout", methods=["POST"])
def dashboard_logout():
    """Clear the unlock flag so the PIN screen shows again."""
    session.pop("dashboard_authed", None)
    return redirect(url_for("dashboard_login"))

# Menu: name -> (price RM per container, description, allergens, pieces per jar).
# Sellers can edit this list. Descriptions show on the customer page.
PRODUCTS = {
    "Almond London": (
        38.00,
        "Round chocolate treat with a whole almond centre, coated in chocolate and dusted with icing sugar.",
        "Tree nuts (almond), dairy, gluten (wheat), egg",
        "40 pcs",
    ),
    "Chocolate Chip": (
        30.00,
        "Crispy-edged cookies loaded with chocolate chips in every bite.",
        "Gluten (wheat), dairy, egg, soy (chocolate)",
        "40 pcs",
    ),
    "Tart Nenas": (
        30.00,
        "Melt-in-the-mouth pastry rolls filled with homemade pineapple jam.",
        "Gluten (wheat), egg, dairy (butter)",
        "40 pcs",
    ),
    "Semperit": (
        30.00,
        "Traditional cornflour-based cookies, soft and melt-in-the-mouth.",
        "Gluten (wheat), egg, dairy",
        "40 pcs",
    ),
    "Kuih Sugee": (
        30.00,
        "Nutty semolina cookies topped with an almond.",
        "Gluten (wheat), tree nuts (almond), egg, dairy",
        "40 pcs",
    ),
}

# Delivery fees by zone (hackathon values, not real-world rates).
DELIVERY_FEES = {"semenanjung": 5.00, "borneo": 10.00}

PICKUP_ADDRESS = "No. 12, Jalan Mawar 3, Taman Raya Indah, 43000 Kajang, Selangor"

PAYMENT_METHODS = {"card": "Kad Debit / Debit Card", "duitnow": "DuitNow QR"}

ORDER_STATUSES = ["paid", "baking", "ready", "delivered"]

# Cookie photos: seller drops image files into static/cookies/ named after the
# product (slugified), or uploads via the Recipes page. Placeholder shows
# when no image exists.
COOKIE_IMG_DIR = Path(__file__).parent / "static" / "cookies"


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def cookie_image_filename(product_name):
    """Return the image filename for a product, or None if none uploaded."""
    for ext in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        candidate = f"{slugify(product_name)}{ext}"
        if (COOKIE_IMG_DIR / candidate).exists():
            return candidate
    return None


@app.template_filter("slugify")
def slugify_filter(value):
    return slugify(value)


@app.route("/dashboard/recipes/upload", methods=["POST"])
def upload_cookie_image():
    """Upload a cookie photo: file input named 'image', product in 'product'."""
    product = request.form.get("product", "")
    file = request.files.get("image")
    if product in PRODUCTS and file and file.filename:
        COOKIE_IMG_DIR.mkdir(parents=True, exist_ok=True)
        ext = Path(file.filename).suffix.lower()
        if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
            # Remove any previous image for this product (any extension).
            for old in COOKIE_IMG_DIR.glob(slugify(product) + ".*"):
                old.unlink()
            file.save(COOKIE_IMG_DIR / (slugify(product) + ext))
    return redirect(url_for("recipes_page"))

# Share of revenue paid to helpers (constant per business decision).
WORKER_SALARY_RATE = 0.15

# Share of revenue reserved for miscellaneous operating costs (packaging,
# labels, transport top-ups, etc.).
OTHERS_RATE = 0.10

# Baking calendar: orders collected this week are baked next week.
# Fixed weekly rhythm (weekday numbers: Mon=0 ... Sun=6):
#   Friday    -> ingredient purchasing
#   Saturday  -> knead doughs for the week
#   Sun-Tue   -> baking days (one cookie type per day, more if needed)
#   Wednesday -> posting day, UNLESS the week has more than
#                BUSY_WEEK_ORDER_LIMIT orders, in which case Wednesday becomes
#                an extra baking day and Thursday becomes posting day.
#   Thursday  -> rest day (only when orders <= BUSY_WEEK_ORDER_LIMIT)
BUSY_WEEK_ORDER_LIMIT = 20

# The calendar model covers these two months (Jan-Feb, 60-day hackathon model).
CALENDAR_MONTHS = [(2027, 2)]

# Seller dashboard gate: PIN required to access any /dashboard page.
DASHBOARD_PIN = "345678"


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
                status TEXT DEFAULT 'paid',    -- paid/baking/ready/delivered
                notes TEXT,                    -- seller's delivery notes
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
        g.db.execute(
            """
            CREATE TABLE IF NOT EXISTS recipe_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product TEXT NOT NULL,
                ingredient TEXT NOT NULL,
                per_jar REAL NOT NULL,         -- quantity per single jar/container
                unit_cost REAL NOT NULL        -- RM per unit of measurement
            )
            """
        )
        g.db.execute(
            """
            CREATE TABLE IF NOT EXISTS calendar_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_date TEXT NOT NULL,       -- ISO date 'YYYY-MM-DD'
                description TEXT NOT NULL,
                done INTEGER DEFAULT 0,
                UNIQUE(task_date, description)
            )
            """
        )
        g.db.commit()
        seed_recipes(g.db)
    return g.db


def seed_recipes(db):
    """Insert example recipes once so the calculator works out of the box."""
    if db.execute("SELECT COUNT(*) FROM recipe_items").fetchone()[0] > 0:
        return
    examples = {
        "Kuih Raya Almond London": [
            ("Almond (g)", 12, 0.09), ("Coklat masak (g)", 40, 0.05),
            ("Tepung gandum (g)", 25, 0.004), ("Mentega (g)", 15, 0.06),
            ("Telur (biji)", 0.2, 0.65),
        ],
        "Chocolate Chip Cookies": [
            ("Tepung gandum (g)", 60, 0.004), ("Mentega (g)", 30, 0.06),
            ("Cip coklat (g)", 35, 0.045), ("Gula perang (g)", 25, 0.005),
            ("Telur (biji)", 0.25, 0.65),
        ],
        "Pineapple Tarts (Nanas Golok)": [
            ("Tepung gandum (g)", 45, 0.004), ("Mentega (g)", 30, 0.06),
            ("Serat nanas (g)", 40, 0.025), ("Telur (biji)", 0.3, 0.65),
        ],
        "Semperit": [
            ("Tepung jagung (g)", 55, 0.006), ("Mentega (g)", 35, 0.06),
            ("Gula icing (g)", 15, 0.008), ("Telur (biji)", 0.2, 0.65),
        ],
        "Kuih Sugee": [
            ("Gandum suji (g)", 50, 0.008), ("Mentega (g)", 30, 0.06),
            ("Almond (g)", 8, 0.09), ("Gula icing (g)", 15, 0.008),
        ],
    }
    for product, rows in examples.items():
        db.executemany(
            "INSERT INTO recipe_items (product, ingredient, per_jar, unit_cost)"
            " VALUES (?, ?, ?, ?)",
            [(product, ing, per, cost) for ing, per, cost in rows],
        )
    db.commit()


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def parse_order_form(form):
    """Return (items, errors) from submitted form data."""
    errors = []
    items = []
    for product_name, (price, _, _, _) in PRODUCTS.items():
        qty = form.get(f"qty_{product_name}", "0").strip()
        if qty and qty.isdigit() and int(qty) > 0:
            items.append((product_name, int(qty), price))
    if not items:
        errors.append("Select at least one cookie with a quantity.")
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
        errors.append("Name is required.")
    if not phone:
        errors.append("Phone number is required.")
    if method == "delivery":
        if zone not in DELIVERY_FEES:
            errors.append("Choose a delivery zone.")
        if not address or not postcode:
            errors.append("Full address and postcode are required for delivery.")
    return {
        "name": name, "phone": phone, "method": method, "zone": zone,
        "address": address, "postcode": postcode,
    }, errors


@app.route("/")
def order_form():
    products = [
        {"name": n, "price": p, "desc": d, "allergens": a, "pcs": pcs,
         "image": cookie_image_filename(n)}
        for n, (p, d, a, pcs) in PRODUCTS.items()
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
            {"name": n, "price": p, "desc": d, "allergens": a, "pcs": pcs,
             "image": cookie_image_filename(n)}
            for n, (p, d, a, pcs) in PRODUCTS.items()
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


@app.before_request
def require_dashboard_pin():
    """Gate every /dashboard page behind the PIN, except the login page itself."""
    path = request.path
    if path.startswith("/dashboard") and path != "/dashboard/login":
        if not dashboard_authed():
            return redirect(url_for("dashboard_login"))


@app.route("/dashboard")
def dashboard():
    db = get_db()
    orders = db.execute(
        "SELECT * FROM orders ORDER BY created_at DESC, id DESC"
    ).fetchall()
    grand_total = sum(o["total"] for o in orders)
    delivery_count = sum(1 for o in orders if o["method"] == "delivery")
    items = db.execute(
        """SELECT product, SUM(quantity) AS total_qty, COUNT(*) AS order_count
           FROM order_items GROUP BY product ORDER BY total_qty DESC"""
    ).fetchall()
    return render_template("dashboard.html", orders=orders, items=items,
                           grand_total=grand_total,
                           delivery_count=delivery_count)


def revenue_split():
    """Split paid revenue into ingredient procurement, salary, and profit."""
    db = get_db()
    order_items = db.execute(
        """SELECT oi.product, oi.quantity, oi.unit_price FROM order_items oi
           JOIN orders o ON o.id = oi.order_id"""
    ).fetchall()
    ingredient_cost = 0.0
    sales = 0.0
    for it in order_items:
        sales += it["quantity"] * it["unit_price"]
        rows = db.execute(
            "SELECT per_jar, unit_cost FROM recipe_items WHERE product = ?",
            (it["product"],),
        ).fetchall()
        for r in rows:
            ingredient_cost += it["quantity"] * r["per_jar"] * r["unit_cost"]
    salary = sales * WORKER_SALARY_RATE
    # Delivery fees collected are not product sales: exclude from salary base
    # but count them in revenue paid by customers.
    fees = db.execute(
        "SELECT COALESCE(SUM(total - (SELECT COALESCE(SUM(quantity*unit_price),0)"
        " FROM order_items oi WHERE oi.order_id = orders.id)), 0) FROM orders"
    ).fetchone()[0]
    revenue = sales + fees
    salary = revenue * WORKER_SALARY_RATE  # constant % of total revenue
    # Others: packaging, labels, transport top-ups, etc. - a fixed share of
    # revenue reserved for miscellaneous operating costs.
    others = revenue * OTHERS_RATE
    profit = revenue - ingredient_cost - salary - others
    return {
        "revenue": revenue, "sales": sales, "fees": fees,
        "ingredient_cost": ingredient_cost, "salary": salary,
        "others": others,
        "profit": profit, "order_count": db.execute(
            "SELECT COUNT(*) FROM orders").fetchone()[0],
    }


@app.route("/dashboard/revenue")
def revenue_page():
    return render_template("revenue.html", split=revenue_split(),
                           worker_rate=int(WORKER_SALARY_RATE * 100),
                           others_rate=int(OTHERS_RATE * 100))


@app.route("/dashboard/orders")
def orders_page():
    db = get_db()
    orders = db.execute(
        "SELECT * FROM orders ORDER BY created_at DESC, id DESC"
    ).fetchall()
    all_items = db.execute("SELECT * FROM order_items").fetchall()
    items_by_order = {}
    for it in all_items:
        items_by_order.setdefault(it["order_id"], []).append(it)
    return render_template("orders_page.html", orders=orders,
                           items_by_order=items_by_order,
                           statuses=ORDER_STATUSES)


@app.route("/dashboard/deliveries")
def deliveries_page():
    db = get_db()
    # Active deliveries: delivery-method orders not yet delivered, PLUS any
    # order already marked delivered (they live here after confirmation).
    deliveries = db.execute(
        "SELECT * FROM orders WHERE (method = 'delivery' AND status != 'delivered')"
        " OR status = 'delivered'"
        " ORDER BY created_at DESC, id DESC"
    ).fetchall()
    all_items = db.execute(
        "SELECT oi.* FROM order_items oi JOIN orders o ON o.id = oi.order_id"
        " WHERE (o.method = 'delivery' AND o.status != 'delivered')"
        " OR o.status = 'delivered'"
    ).fetchall()
    items_by_order = {}
    for it in all_items:
        items_by_order.setdefault(it["order_id"], []).append(it)
    zones = {"semenanjung": 0, "borneo": 0}
    for d in deliveries:
        if d["zone"] in zones:
            zones[d["zone"]] += 1
    deliveries = [dict(d) for d in deliveries]  # dicts so Jinja selectattr works
    return render_template("deliveries.html", deliveries=deliveries,
                           items_by_order=items_by_order, zones=zones,
                           statuses=ORDER_STATUSES)


@app.route("/dashboard/status/<int:order_id>", methods=["POST"])
def update_status(order_id):
    """Update an order's status.

    'delivered' requires a second confirmation: the form must carry
    confirm=delivered (the UI posts once to ask, once to confirm).
    """
    status = request.form.get("status", "")
    if status == "delivered" and request.form.get("confirm") != "delivered":
        return redirect(request.form.get("back", url_for("dashboard")))
    if status in ORDER_STATUSES:
        db = get_db()
        db.execute("UPDATE orders SET status = ? WHERE id = ?",
                   (status, order_id))
        db.commit()
    return redirect(request.form.get("back", url_for("dashboard")))


@app.route("/dashboard/notes/<int:order_id>", methods=["POST"])
def save_notes(order_id):
    """Save the seller's notes on a delivered order."""
    notes = request.form.get("notes", "").strip()
    db = get_db()
    db.execute("UPDATE orders SET notes = ? WHERE id = ?", (notes, order_id))
    db.commit()
    return redirect(url_for("deliveries_page"))


@app.route("/dashboard/recipes")
def recipes_page():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM recipe_items ORDER BY product, ingredient"
    ).fetchall()
    by_product = {}
    for r in rows:
        by_product.setdefault(r["product"], []).append(r)
    cost_by_product = {
        p: sum(i["per_jar"] * i["unit_cost"] for i in items)
        for p, items in by_product.items()
    }
    product_images = {n: cookie_image_filename(n) for n in PRODUCTS}
    return render_template("recipes.html", by_product=by_product,
                           cost_by_product=cost_by_product,
                           products=PRODUCTS,
                           product_images=product_images)


@app.route("/dashboard/recipes/add", methods=["POST"])
def add_recipe_item():
    product = request.form.get("product", "").strip()
    ingredient = request.form.get("ingredient", "").strip()
    per_jar = request.form.get("per_jar", "0")
    unit_cost = request.form.get("unit_cost", "0")
    if product in PRODUCTS and ingredient:
        try:
            db = get_db()
            db.execute(
                "INSERT INTO recipe_items (product, ingredient, per_jar, unit_cost)"
                " VALUES (?, ?, ?, ?)",
                (product, ingredient, float(per_jar), float(unit_cost)),
            )
            db.commit()
        except ValueError:
            pass
    return redirect(url_for("recipes_page"))


@app.route("/dashboard/recipes/delete/<int:item_id>", methods=["POST"])
def delete_recipe_item(item_id):
    db = get_db()
    db.execute("DELETE FROM recipe_items WHERE id = ?", (item_id,))
    db.commit()
    return redirect(url_for("recipes_page"))


@app.route("/dashboard/recipes/update/<int:item_id>", methods=["POST"])
def update_recipe_item(item_id):
    """Edit one ingredient row: name, per-jar quantity, and unit cost."""
    ingredient = request.form.get("ingredient", "").strip()
    per_jar = request.form.get("per_jar", "").strip().replace(",", ".")
    unit_cost = request.form.get("unit_cost", "").strip().replace(",", ".")
    if ingredient:
        try:
            db = get_db()
            db.execute(
                "UPDATE recipe_items SET ingredient = ?, per_jar = ?, unit_cost = ?"
                " WHERE id = ?",
                (ingredient, float(per_jar), float(unit_cost), item_id),
            )
            db.commit()
        except ValueError:
            pass
    return redirect(url_for("recipes_page"))


@app.route("/dashboard/recipes/delete-product", methods=["POST"])
def delete_product_recipe():
    """Delete the whole recipe of one cookie (all its ingredient rows)."""
    product = request.form.get("product", "")
    if product in PRODUCTS:
        db = get_db()
        db.execute("DELETE FROM recipe_items WHERE product = ?", (product,))
        db.commit()
    return redirect(url_for("recipes_page"))


@app.route("/dashboard/calculator", methods=["GET", "POST"])
def calculator_page():
    """Calculator now lives inside the Recipes page; render that template."""
    db = get_db()
    rows = db.execute("SELECT * FROM recipe_items").fetchall()
    by_product = {}
    for r in rows:
        by_product.setdefault(r["product"], []).append(r)
    cost_by_product = {
        p: sum(i["per_jar"] * i["unit_cost"] for i in items)
        for p, items in by_product.items()
    }
    product_images = {n: cookie_image_filename(n) for n in PRODUCTS}

    result = None
    if request.method == "POST":
        mode = request.form.get("mode", "batch")
        # Gather quantities entered per product.
        qtys = {}
        for product in PRODUCTS:
            q = request.form.get(f"calc_{product}", "0").strip()
            if q.isdigit() and int(q) > 0:
                qtys[product] = int(q)
        # Aggregate totals across all products selected.
        totals = {}
        total_cost = 0.0
        for product, jars in qtys.items():
            for r in by_product.get(product, []):
                key = r["ingredient"]
                amount = jars * r["per_jar"]
                totals[key] = totals.get(key, 0.0) + amount
                total_cost += amount * r["unit_cost"]
        result = {
            "mode": mode,
            "qtys": qtys,
            "totals": sorted(totals.items()),
            "total_cost": total_cost,
        }
    return render_template("recipes.html", by_product=by_product,
                           cost_by_product=cost_by_product,
                           product_images=product_images,
                           products=PRODUCTS, result=result)


# Orders placed before the calendar model starts (Jan 2027) are all counted
# into the model's first collection week (the first week of January).
CALENDAR_MODEL_START = date(2027, 1, 1)

# The single baking window: all pre-model orders bake in this week.
# Owner request: keep the bake window to the first week of February 2027
# (Mon 1 Feb - Sun 7 Feb) so the demo calendar shows one populated cycle.
BAKE_WINDOW_MONDAY = date(2027, 2, 1)

# A full bake cycle now fits ONE week: Mon (purchase) + Tue (knead) +
# Wed/Thu/Fri/Sat baking, Sunday as the extra/flex day. Orders collected the
# previous week are baked in this cycle.
BAKE_DAYS = [2, 3, 4, 5]  # Wednesday, Thursday, Friday, Saturday (baking slots)


def week_order_counts():
    """Count orders per ISO week (Mon-Sun) based on order creation date.

    Orders placed before the calendar model window (before Jan 2027) are
    tallied into the first week of the model so the calendar has a realistic
    first bake week.
    """
    db = get_db()
    rows = db.execute(
        "SELECT created_at, id FROM orders"
    ).fetchall()
    counts = {}
    for r in rows:
        # created_at format: 'YYYY-MM-DD HH:MM:SS'
        try:
            d = date.fromisoformat(r["created_at"][:10])
        except ValueError:
            continue
        if d < CALENDAR_MODEL_START:
            # Pre-model orders (e.g. December 2026 test/live orders) count
            # toward the first collection week: Mon 25 Jan 2027 (the week
            # before the bake window of Mon 1 Feb 2027).
            d = date(2027, 1, 25)
        monday = d - timedelta(days=d.weekday())
        counts[monday] = counts.get(monday, 0) + 1
    return counts


def week_cookies(db, collect_monday):
    """Cookie types ordered during the collection week ending before bake week.

    Returns cookies in menu order (PRODUCTS order) as (name, total_qty).
    All orders tallied so far count toward the current cycle (the system
    bakes everything collected up to the cycle's purchase day).
    """
    rows = db.execute(
        "SELECT product, SUM(quantity) AS qty FROM order_items"
        " GROUP BY product"
    ).fetchall()
    by_name = {r["product"]: r["qty"] for r in rows}
    return [(name, by_name[name]) for name in PRODUCTS if name in by_name]


def cycle_bake_schedule(day, week_counts, db):
    """Return the task list for one calendar day, or [] if the day is idle.

    One-week cycle: Mon (purchase) + Tue (knead) + Wed/Thu/Fri baking, with
    cookie types distributed by Hund's rule (owner's idea): fill each baking
    day singly first, pair only when there are more types than days.
    Saturday is ALWAYS the posting day and Sunday is ALWAYS the rest day —
    never compromised. With <=2 types, posting compresses: it moves to the
    day immediately after the last bake (Thu for 1 type, Fri for 2 types).
    """
    weekday = day.weekday()  # Mon=0 ... Sun=6

    # Owner request: only the fixed bake window week (Mon 11 - Sun 17 Jan 2027)
    # generates tasks; all other weeks stay empty.
    cycle_monday = day - timedelta(days=weekday)
    if cycle_monday != BAKE_WINDOW_MONDAY:
        return []

    # Cookie source: the collection week = the week before this cycle week.
    collect_monday = cycle_monday - timedelta(days=7)

    cookies = week_cookies(db, collect_monday)
    if not cookies:
        return []

    n_types = len(cookies)
    total_jars = sum(q for _, q in cookies)
    # Order count driving the cycle = orders tallied for the collection week.
    n_bake_week = week_counts.get(collect_monday, 0)
    if n_bake_week == 0:
        # Fallback: orders exist but were placed before the tally window;
        # use total jar count so the cycle still shows meaningful numbers.
        n_bake_week = total_jars

    # Assign cookies to baking slots by Hund's rule (owner's idea): fill
    # Wed, Thu, Fri singly first (one type per day); only once every baking
    # day has one type do second types "pair" into days, earliest first.
    # With 1-3 types all days are singly occupied; with 4 types Wed pairs;
    # with 5 types Wed+Thu pair (2-2-1 layout).
    bake_days = [2, 3, 4]  # Wed, Thu, Fri (by weekday)
    assignment = {}  # weekday -> list of "Name xQty" strings
    for idx, (name, qty) in enumerate(cookies):
        slot = bake_days[idx % len(bake_days)]  # singles first, then pairing
        assignment.setdefault(slot, []).append(f"{name} x{qty}")

    def cookie_list(names):
        return ", ".join(names)

    # Tasks are "Title|Detail" pairs: the template renders the title bold on
    # its own line, with the elaboration on a second line.
    # With <=2 types, posting compresses to the day right after the last
    # bake (1 type -> posted Thursday; 2 types -> posted Friday). With 3+
    # types, Saturday is always the posting day.
    posting_day = {1: 3, 2: 4}.get(n_types, 5)  # Thu / Fri / Sat (weekday)

    if weekday == 0:  # Monday
        return [f"Ingredient Procurement|For {n_bake_week} orders / {n_types} cookie types"]
    if weekday == 1:  # Tuesday
        return ["Knead Dough Day|Prepare the dough for this cycle's bakes"]
    if weekday in (2, 3, 4):  # Wednesday-Friday: baking slots
        names = assignment.get(weekday, [])
        if names:
            return [f"Baking Day|{cookie_list(names)}"]
        if weekday == posting_day:
            return ["Posting Day|Courier runs & pickup handovers"]
        # Day is free (all types baked on earlier days): rest day.
        return ["Rest Day|No cookie type left to bake today"]
    if weekday == 5:  # Saturday
        if weekday == posting_day:
            return ["Posting Day|Courier runs & pickup handovers"]
        return ["Rest Day|Posting already done earlier this week"]
    if weekday == 6:  # Sunday: always rest
        return ["Rest Day|Weekly rest"]
    return []


def tasks_for_date(day, week_counts):
    """Kept for compatibility; delegates to cycle_bake_schedule."""
    db = get_db()
    return cycle_bake_schedule(day, week_counts, db)


def ensure_week_tasks(day, week_counts):
    """Sync the tasks for the whole week containing `day` with current data.

    Task descriptions are regenerated from the weekly rhythm so order counts
    stay accurate; ticked-off tasks (done=1) keep their text and state.
    """
    db = get_db()
    monday = day - timedelta(days=day.weekday())
    for i in range(7):
        d = monday + timedelta(days=i)
        generated = tasks_for_date(d, week_counts)
        existing = db.execute(
            "SELECT id, description, done FROM calendar_tasks WHERE task_date = ?",
            (d.isoformat(),),
        ).fetchall()
        existing_descs = {r["description"] for r in existing if r["done"]}
        for desc in generated:
            if desc in existing_descs:
                continue
            # Replace any stale unticked task(s) for this day with current text.
            db.execute("DELETE FROM calendar_tasks WHERE task_date = ? AND done = 0",
                       (d.isoformat(),))
            db.execute(
                "INSERT INTO calendar_tasks (task_date, description) VALUES (?, ?)",
                (d.isoformat(), desc),
            )
    db.commit()


# Special-day tags shown on the calendar: date -> (label, CSS class).
CALENDAR_SPECIAL_DAYS = {
    date(2027, 2, 8): ("Ramadan Begins", "ramadan"),
}


@app.route("/dashboard/calendar")
def calendar_page():
    db = get_db()
    week_counts = week_order_counts()
    today = date.today()

    months = []
    for year, month in CALENDAR_MONTHS:
        matrix = calmod.Calendar(firstweekday=0).monthdayscalendar(year, month)
        weeks = []
        for wk in matrix:
            row = []
            for dnum in wk:
                if dnum == 0:
                    row.append(None)
                    continue
                d = date(year, month, dnum)
                ensure_week_tasks(d, week_counts)
                tasks = db.execute(
                    "SELECT * FROM calendar_tasks WHERE task_date = ? ORDER BY id",
                    (d.isoformat(),),
                ).fetchall()
                special = CALENDAR_SPECIAL_DAYS.get(d)
                row.append({
                    "date": d,
                    "tasks": tasks,
                    "done": all(t["done"] for t in tasks) if tasks else False,
                    "is_today": d == today,
                    "special": special,
                })
            weeks.append(row)
        months.append({
            "name": f"{calmod.month_name[month]} {year}",
            "weeks": weeks,
        })

    total_orders = sum(week_counts.values())
    return render_template("calendar.html", months=months,
                           busy_limit=BUSY_WEEK_ORDER_LIMIT,
                           total_orders=total_orders)


@app.route("/dashboard/calendar/tick/<int:task_id>", methods=["POST"])
def tick_task(task_id):
    db = get_db()
    row = db.execute("SELECT done FROM calendar_tasks WHERE id = ?",
                     (task_id,)).fetchone()
    if row is not None:
        db.execute("UPDATE calendar_tasks SET done = ? WHERE id = ?",
                   (0 if row["done"] else 1, task_id))
        db.commit()
    return redirect(url_for("calendar_page"))


if __name__ == "__main__":
    app.run(debug=True)
