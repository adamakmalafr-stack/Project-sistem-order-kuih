"""Check the created_at timestamps of current orders."""
import sqlite3

db = sqlite3.connect("orders.db")
db.row_factory = sqlite3.Row
rows = db.execute(
    "SELECT id, customer_name, created_at FROM orders ORDER BY id"
).fetchall()
with open("dates.txt", "w", encoding="utf-8") as f:
    for r in rows:
        f.write(f"#{r['id']} {r['customer_name']} -> {r['created_at']}\n")
db.close()
