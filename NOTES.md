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
- **Revenue split (updated 2026-12-06, owner request):** four categories —
  ingredient procurement (real cost from recipes × ordered quantities),
  **worker salary = 15% of total revenue**, **Others = 10% of revenue**
  (packaging, labels, transport top-ups), profit = remainder. Rates are
  `WORKER_SALARY_RATE` and `OTHERS_RATE` in app.py. Salary and Others are
  both based on total revenue (product sales + delivery fees).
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

1. **Dashboard password gate (owner-approved, pending):** all `/dashboard`
   routes are currently public — add a simple login (one password) before
   submitting to judges. Owner asked to note this; build on request.
2. **Option A — recipes as code (owner-approved, pending):** move seeded
   recipe data into a `recipes.py` file so recipe edits are version-controlled
   in the repo. Owner asked to note this; execute when owner calls for it.
   (Context: dashboard recipe edits live in `orders.db`, which is git-ignored,
   so they are NOT saved to GitHub.)
3. Real cookie photos (replace emoji placeholder frames).
4. Real DuitNow QR generation (needs the seller's DuitNow merchant info).
5. WhatsApp seller notification (demo `wa.me` version; system-sent version
   needs WhatsApp Business API + gateway webhook for real payment proof).
6. Email receipts for customers (needs email field on the form + email API).
7. Online deployment on a real host (ngrok tunnel is temporary and tied to
   the owner's laptop; URL changes on restart).
8. Postcode validation (Malaysian postcode dataset/state ranges) and phone
   number validation (`phonenumbers` library) — explained to owner, not built.

## v4 Baking Calendar (added 2026-12-06, refined same day)

- `/dashboard/calendar`: two month grids (Jan-Feb 2027, `CALENDAR_MONTHS`
  constant in app.py).
- **v7 cycle model (owner request, 2026-12-07, Hund's rule):** one-week
  rolling cycle (Mon buy, Tue knead) with baking on Wed/Thu/Fri only.
  Cookie types are distributed by **Hund's rule** (owner's chemistry
  analogy): fill each baking day singly first, pair only when types exceed
  days — 1-3 types = 1-1-1 (with rest days after), 4 types = 2-1-1,
  5 types = 2-2-1. **Saturday is ALWAYS posting day, Sunday is ALWAYS rest
  day** — never compromised. Exception: with <=2 types, posting compresses
  to the day immediately after the last bake (1 type -> posted Thu, 2 types
  -> posted Fri), giving extra rest days. Nothing overflows to next week.
- **Fixed bake window (owner request, 2026-12-07):** since all test orders
  date from 2026, tasks generate ONLY in the first week of February 2027
  (`BAKE_WINDOW_MONDAY = 2027-02-01`, Mon 1 - Sun 7 Feb). The calendar shows
  February only (`CALENDAR_MONTHS = [(2027, 2)]`; January removed). Every
  other week stays empty. Pre-2027 orders tally into the Jan 25 collection
  week (the week before the bake window). To make the calendar live again
  later, remove the window check in `cycle_bake_schedule`.
- **Refinement (owner request):** tasks are generated ONLY for cycles that
  have orders — no orders, empty day cells ("no tasks"). All-English task
  text, no emojis. Tick-off unchanged.
- Tasks are auto-generated per cycle and stored in `calendar_tasks` table;
  unticked tasks regenerate when orders change, ticked tasks (done=1) keep
  their text/state. Tick via the checkbox button on each day cell.
- **Pre-model tally (owner request):** all orders placed before Jan 2027
  (`CALENDAR_MODEL_START`) are counted into the model's first cycle, so the
  first bake cycle (Fri 8 Jan - Thu 14 Jan 2027) reflects early/real orders
  like Adam's Dec 2026 order.
- **Data note:** the orders DB was reset to zero at the owner's request on
  2026-12-06 (after demo recording/pricing changes). Orders, order items and
  calendar tasks were cleared; recipes (40 rows of real data) and photos are
  untouched. New orders from teammates will populate everything fresh.
- **Language policy final (owner request, 2026-12-06):** the ENTIRE app is
  English-only now — seller pages and buyer pages alike. Cookie names keep
  their traditional names (Almond London, Tart Nenas, Semperit, Kuih Sugee)
  since those are product names, not interface language. Cookie descriptions
  and form validation errors were rewritten in English too.
- **Recipes page structure (updated 2026-12-06, owner request):** the
  Calculator now lives INSIDE the Recipes page as a tabbed section
  (Recipe Per Jar / Ingredient Calculator / Cookie Photos tabs). The
  Calculator nav item was removed; `/dashboard/calculator` still works
  (renders the merged Recipes template, showing the calculator tab after
  a calculation). `templates/calculator.html` was deleted.
- **Color theme (owner request, 2026-12-06):** all pages use the owner's
  8-color palette: #84888C medium grey, #BABCBF silver, #F2F2F2 off-white,
  #164DF2 bright royal blue (primary/accents), #486CD9 periwinkle (hover),
  #5A73B1 steel blue (delivery badges), #3DF2E0 bright aqua (ready/done
  states), #F8FCFF ice white (card backgrounds). Replaced the old cream/
  orange Raya theme. Palette comment is documented at the top of each
  template's style block.
- **Real recipe data loaded (owner request, 2026-12-06):** the seeded example
  recipes were replaced with the owner's actual recipes (40-piece batches,
  per-jar ingredient amounts and costs). Per-jar ingredient cost now:
  Almond London RM29.45, Chocolate Chip RM16.94, Kuih Sugee RM11.17,
  Semperit RM10.32, Tart Nenas RM16.15. These feed the Revenue split and
  the ingredient Calculator. Data lives in the recipe_items DB table
  (git-ignored); the owner may want Option A (recipes as code) later so
  these numbers are version-controlled.
- **Product names (owner request, 2026-12-06):** menu items are "Almond
  London", "Chocolate Chip", "Tart Nenas", "Semperit", "Kuih Sugee".
  Historical order/recipe rows were migrated to the new names, and cookie
  image files renamed to match (almond_london.webp, chocolate_chip.webp,
  tart_nenas.webp, semperit.webp, kuih_sugee.webp in static/cookies/).
- **Dashboard background (owner request, 2026-12-06):** Raya-themed image
  (ketupat + mosque motif) added as seller dashboard background via
  `static/raya-bg.jpg`, rendered at 30% opacity with a fixed `body::before`
  layer so cards stay readable. Applies to all seller pages (shared
  seller_base.html); customer pages keep the plain grey background.

## Knowledge for New Sessions

- **Dashboard PIN gate (added 2026-12-07, owner request):** all `/dashboard`
  pages require a PIN — `DASHBOARD_PIN = "345678"` in app.py (Roadmap item 1,
  now done). Implemented as a `before_request` hook checking
  `session["dashboard_authed"]`; login page at `/dashboard/login`
  (Raya-themed 🔒 card, `dashboard_login.html`). Wrong PIN shows an error;
  correct PIN opens the dashboard and the browser session remembers it.
  Buyer pages (`/`, `/details`, `/payment`, `/pay`, `/order/<id>`) remain
  public. Owner asked not to reveal the PIN in the demo video recording.
  **PENDING (execute on owner request):** add a judge hint to the login page
  — a small yellow sticky-note style chip under the PIN box reading
  "Demo PIN: 345678" (gold styling, .sticky-note class), so judges can access
  the live link during assessment. Owner will call for it before submission.
- **Status flow (owner request, 2026-12-06):** statuses are now
  `paid / baking / ready / delivered` — "baru" was removed; new orders
  default to `paid` (demo payment marks them paid at checkout). Selecting
  "delivered" requires a SECOND confirmation (browser confirm dialog +
  server-side `confirm=delivered` field; unconfirmed requests are ignored).
  Confirmed delivered orders move to the Deliveries page's "Delivered Orders"
  section (regardless of pickup/delivery method) where the seller can edit a
  per-order **notes** field (`orders.notes` column, added via ALTER TABLE).
  Active orders page hides delivered orders. DB migration was applied
  manually; new databases get the column from CREATE TABLE.
- Where things are: routes + DB logic in `app.py`; pages in `templates/`
  (order_form, details_summary, payment, confirmation; seller pages extend
  seller_base.html); design is plain CSS inside each template.
- To restart the dev server after a reboot: `python app.py` in the project
  folder.
- Keep `orders.db` out of git (already in `.gitignore`) — it is local test data.
- To simulate a test order with curl:
  `curl -s -X POST http://127.0.0.1:5000/submit -d "name=Test" -d "phone=0123456789" -d "method=pickup" -d "qty_Chocolate Chip Cookies=2"`

