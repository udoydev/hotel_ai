# HotelAI: handover note

Hi,

This is the HotelAI project (React + Django REST Framework + MySQL, with four AI modules: chatbot,
room recommender, revenue forecasting and review sentiment). This note covers how to run it, what has
been tested and what is still open.

## Run it
Follow `README.md`, sections 1 to 5. In short:

1. **Database:** MySQL 8, either installed locally or in Docker (both commands are in the README).
2. **Backend** (in `backend/`): create a virtual environment, `pip install -r requirements.txt`,
   copy `.env.example` to `.env` and fill in `SECRET_KEY` and the DB password, then run
   `python manage.py migrate`.
3. **Data and models:** trained models are already in `ml_models/`. To rebuild them, or to create demo data:
   `make_synthetic_data` → `train_sentiment` → `train_revenue` → `seed_demo` (this order matters).
   The real booking dataset isn't in the zip. The download command is in `datasets/bookings/SOURCE.md`.
4. **Start:** `python manage.py runserver` and, in `frontend/`, `npm install` then `npm run dev`.
   Open http://localhost:5173.

Demo logins (after `seed_demo`): `admin1`, `manager1`, `reception1`, `customer1`–`3`, password `DemoPass#2026`.
They're for demo use only.

The zip contains no passwords, keys or database. You create your own `.env`.

## What has been verified (2026-12-15)
- 90 automated backend tests pass on MySQL 8.4.
- Double booking under concurrent requests is tested: 10 simultaneous attempts, exactly 1 succeeds.
- All 9 browser UI checks pass. 3 bugs found during testing were fixed.
- The revenue model is trained on the real *Hotel Booking Demand* dataset. It beats a naive baseline,
  but R² ≈ 0.03, so its predictive power is weak.
- The security scan is clean (pip-audit, npm audit) and API response times are measured.

Full evidence: `documentation/TEST_REPORT.md`. What changed and why: `documentation/CHANGES_MADE.md`.

## Still open
1. **Sentiment model:** trained on synthetic text only. Its scores aren't real results until it's
   retrained on a real review dataset.
2. **Usability / UAT:** not done yet. It needs real participants (plan in `TEST_REPORT.md`).
3. **OpenAI chatbot:** tested only with a fake client. Without an `OPENAI_API_KEY` the chatbot runs
   in rule-based mode, which works.
4. **Payments:** recorded manually by reception. No real bKash/Nagad/card gateway is connected.

If something doesn't start, check the two terminal windows (backend and frontend) for the error first.
