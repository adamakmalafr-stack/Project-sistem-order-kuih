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

## Editing the Menu

Cookie types and prices (RM per container) are in the `PRODUCTS` dict at the top
of `app.py`. Edit, save, refresh the browser.
