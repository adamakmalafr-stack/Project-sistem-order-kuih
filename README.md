# Project-sistem-order-kuih 🍪

**Sistem pesanan kuih Raya untuk peniaga kecil / A Raya cookie ordering system for small home businesses.**

## The Problem

During Ramadan in Malaysia, many housewives run small cookie businesses for extra
income before Eid. They sell through WhatsApp (personal contacts), Instagram
(public customers), and word of mouth at their spouse's office — but take orders
by hand: written on paper or in private messages. Details get lost, especially
delivery addresses, and there's no easy way to tally orders for ingredient
shopping.

## The Solution

A simple bilingual (Malay/English) web app with two sides:

- **Customer page** (`/`): pick any number of cookie types + quantities in one
  order, see clear prices, choose self-pickup or delivery (+RM8, requires full
  address + postcode). Gets a receipt page with the exact total.
- **Seller dashboard** (`/dashboard`): order count, revenue, a per-cookie
  ingredient tally (total containers to bake), and every order listed with
  delivery addresses clearly flagged.

## Tech Stack

- **Python 3.12 + Flask** (web framework)
- **SQLite** (file-based database `orders.db` — created automatically on first run)
- Plain HTML/CSS templates (no frontend framework, easy for beginners to edit)

## How to Run

```bash
pip install -r requirements.txt
python app.py
```

Then open `http://127.0.0.1:5000` (customer form) or
`http://127.0.0.1:5000/dashboard` (seller view). The server only runs while
`python app.py` is active.

## Baking Calendar

The seller's calendar auto-plans one baking cycle per week (Monday start):

- **Monday** — ingredient purchasing (for the previous week's orders)
- **Tuesday** — knead the cycle's doughs
- **Wednesday–Saturday** — baking days, one cookie type per day, named after
  the actual cookies ordered (in menu order, with quantities)
- **Sunday** — extra/flex day: if more than 4 cookie types were ordered, it
  bakes the overflow (up to 2 types); otherwise it is a **rest day**. Rest is
  "earned" when the week's order count is within `BUSY_WEEK_ORDER_LIMIT`
  (constant in `app.py`, default 20).
- **Posting** happens on the first day after the last baking day.

Tasks appear only for weeks that have orders to bake. In the current demo
setup, the schedule is pinned to the week of **Mon 1 – Sun 7 February 2027**
(`BAKE_WINDOW_MONDAY` in `app.py`); the calendar shows February 2027 only.

## Restarting the Computer (ngrok demo setup)

The live demo link is served from this laptop via ngrok. A restart or
Windows update stops both the Flask server and the tunnel, and **the ngrok
URL changes on every restart**. Recovery:

1. Open ILMUcode in this workspace and ask to "start server and tunnel"
   (see NOTES.md — any session can do this).
2. Verify the site, then **update the submitted/submitted link** with the
   new ngrok URL (get it via `curl http://127.0.0.1:4040/api/tunnels`).
3. Tip: pause Windows Update before demo day and restart on your own
   schedule — an unexpected overnight restart is the usual cause of a dead
   link.

Permanent fix (post-hackathon): deploy to a free host (e.g. PythonAnywhere)
so the site no longer depends on this laptop.

## Editing the Menu

Cookie types and prices (RM per container) are in the `PRODUCTS` dict at the top
of `app.py`. Edit, save, refresh the browser.
