# NOTES.md — Project Memory & Working Notes

> This file is the project's memory. Any new assistant session (or teammate)
> should read this plus README.md first to get caught up.
> Owner: adamakmalafr-stack (GitHub). Last updated: 2026-12-04.

## Context & Working Style

- This is a **hackathon mock project**; the owner is very new to coding and is
  learning the workflow (code → run → test → commit → push) alongside building.
- Owner mixes **English and Malay** freely; pages are bilingual (MS/EN).
- The owner asked for **automatic commit+push after each completed feature**
  (test before pushing so broken code never goes up).
- Owner prefers plain-language explanations of concepts (git, servers, etc.)

## Decisions Made

- Python/Flask + SQLite, plain HTML/CSS templates — chosen for simplicity.
- Bilingual pages (Malay first, English second).
- **v2 decisions:** cookie menu entries carry descriptions + allergen info
  (shown via collapsible "Maklumat kuih" toggles); quantities use +/− buttons;
  cookie images are emoji-in-a-dashed-frame placeholders until real photos.
- Delivery zones: **Semenanjung RM5, Borneo (Sabah/Sarawak) RM10**
  (hackathon values, deliberately unrealistic).
- Pickup address shown on form: No. 12, Jalan Mawar 3, Taman Raya Indah,
  43000 Kajang, Selangor (owner's placeholder address).
- **Checkout is 3 steps:** form → review (details_summary) → payment →
  confirmation. Draft order is held in a Flask session until paid.
- Payment: debit card (demo fields, not stored) or DuitNow QR (sample
  placeholder QR image, real QR generation is future work). Orders are marked
  `payment_status='paid'` on submit — demo mode, no real money. The team
  decided AGAINST real gateway integration for the hackathon; the webhook
  architecture was explained (gateway confirms → mark paid → notify seller)
  and can be pitched verbally.
- Orders have a `status` column (baru/paid/baking/ready); seller updates it
  from a dropdown on the dashboard.
- **v3 decisions:** seller dashboard has departments (nav: Home, Revenue,
  Orders, Deliveries, Recipes, Calculator) via shared `seller_base.html`.
  - **Revenue split:** ingredient procurement (real cost from recipes ×
    ordered quantities) + worker salary (constant
    `WORKER_SALARY_RATE = 15%` of product sales) + profit (remainder).
    Delivery fees count in revenue but not in the salary base.
  - **Recipes:** per-cookie ingredient lists stored in `recipe_items` table
    (ingredient, per_jar quantity, unit_cost RM). Seeded with example recipes;
    seller can add/delete rows on the Recipes page. Shows cost per jar.
  - **Calculator:** enter jars per cookie (batch or weekly mode) → aggregated
    shopping list (grams/units per ingredient) + total ingredient cost.
- GitHub auth via `gh` CLI (HTTPS); git identity set to
  `adamakmalafr-stack` / `adamakmalafr-stack@users.noreply.github.com`.

## Current Status

- **v3 working & pushed** (commit eb43d85, nav fix 6a4ea9f): everything from
  v2 plus seller dashboard departments, revenue split page, recipes manager
  with per-jar ingredient costs, batch/weekly ingredient calculator, and
  dedicated orders/deliveries pages with status dropdowns. Tested end-to-end.
- Server runs via `python app.py` on `http://127.0.0.1:5000`
  (debug mode auto-reloads on code changes).
- **Public URL via ngrok tunnel:** ngrok installed (v3.39.13, authtoken saved),
  tunnel started with `ngrok http 5000`. URL changes each restart — check
  ngrok's local API: `curl http://127.0.0.1:4040/api/tunnels`. Site is online
  only while laptop is on and both processes (Flask + ngrok) run. For a
  permanent deployment, use a real host (PythonAnywhere/Render/Railway).

## Roadmap (agreed next features, not yet built)

1. Real cookie photos (replace emoji placeholder frames).
2. Real DuitNow QR generation (needs the seller's DuitNow merchant info).
3. WhatsApp seller notification (demo `wa.me` version; system-sent version
   needs WhatsApp Business API + gateway webhook for real payment proof).
4. Email receipts for customers (needs email field on the form + email API).
5. Delivery date planning (pickup/delivery schedule for the seller).
6. Online deployment so teammates can access the app (currently localhost only).
7. Postcode validation (Malaysian postcode dataset/state ranges) and phone
   number validation (`phonenumbers` library) — explained to owner, not built.

## Knowledge for New Sessions

- Where things are: routes + DB logic in `app.py`; pages in `templates/`
  (order_form, confirmation, dashboard); design is plain CSS inside each
  template's `<style>` block.
- To restart the dev server after a reboot: `python app.py` in the project
  folder.
- Keep `orders.db` out of git (already in `.gitignore`) — it is local test data.
- To simulate a test order with curl:
  `curl -s -X POST http://127.0.0.1:5000/submit -d "name=Test" -d "phone=0123456789" -d "method=pickup" -d "qty_Chocolate Chip Cookies=2"`
