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
- Delivery fee fixed at RM8; delivery orders require address + postcode.
- Prices live in the `PRODUCTS` dict in `app.py` so the seller can edit easily.
- GitHub auth via `gh` CLI (HTTPS); git identity set to
  `adamakmalafr-stack` / `adamakmalafr-stack@users.noreply.github.com`.

## Current Status

- **v1 working & pushed** (commit 4e5ab17): order form with multi-item orders,
  validation, confirmation/receipt page, seller dashboard with ingredient tally
  and delivery flags. Tested end-to-end (order submitted via curl, dashboard
  verified) and the test database was deleted after testing.
- Server runs via `python app.py` on `http://127.0.0.1:5000`
  (debug mode auto-reloads on code changes).

## Roadmap (agreed next features, not yet built)

1. **Order status tracking** — seller marks orders baru/paid/baking/ready.
2. Delivery date planning (pickup/delivery schedule for the seller).
3. Online deployment so teammates can access the app (currently localhost only).

## Knowledge for New Sessions

- Where things are: routes + DB logic in `app.py`; pages in `templates/`
  (order_form, confirmation, dashboard); design is plain CSS inside each
  template's `<style>` block.
- To restart the dev server after a reboot: `python app.py` in the project
  folder.
- Keep `orders.db` out of git (already in `.gitignore`) — it is local test data.
- To simulate a test order with curl:
  `curl -s -X POST http://127.0.0.1:5000/submit -d "name=Test" -d "phone=0123456789" -d "method=pickup" -d "qty_Chocolate Chip Cookies=2"`
