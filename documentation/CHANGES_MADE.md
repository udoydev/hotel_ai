# Changes made to the original hotel-ai project

The original ZIP was kept unchanged as a backup (hotel-ai.original.zip). Only the 4 changes below were made.
Each one fixes a problem that was reproduced by running the project (not guessed).

| # | File | Problem reproduced | Change |
|---|------|--------------------|--------|
| 1 | frontend/vite.config.js | If port 5173 is busy, Vite silently moves to 5174. The backend allows CORS only for port 5173, so every API call then fails ("Cannot reach the server"). | Added `strictPort: true` so Vite stops with a clear error instead. |
| 2 | backend/accounts/models.py + backend/accounts/migrations/0002_alter_user_managers.py | `python manage.py createsuperuser` created a user with role CUSTOMER, so the React app showed guest pages, not the admin pages. | Added `HotelUserManager` so superusers get role ADMIN. The migration is state-only (no SQL runs, no data changes). |
| 3 | backend/analytics/views.py | The "last 30 days" payments query used a `created_at__date` lookup. On MySQL with a non-UTC TIME_ZONE (Asia/Dhaka), Django needs MySQL time-zone tables for this lookup. Not tested on MySQL here, so this is a preventive change. | Replaced with a plain datetime comparison (`created_at__gte=now - 30 days`). |
| 4 | README.md | Running `seed_demo` before `train_sentiment` left all 60 demo reviews as UNCLASSIFIED (reproduced), so the sentiment panel was empty. | Reordered the commands and added the repair command. |

Nothing else was changed. All 85 original tests still pass after these changes.

## Round 2 (2026-12-15): completion and verification
Each code change below fixes a problem found while running the app on MySQL and testing it in a browser.
Details and evidence: `TEST_REPORT.md`. Result: 90 tests pass on MySQL.

| # | File | Problem found | Change |
|---|------|---------------|--------|
| 5 | backend/reservations/test_concurrency.py (new) | Concurrent double booking had never been tested. | 2 MySQL-only tests: 10 threads book the same room at once. Verified they fail when the row lock is removed (7 of 10 bookings succeeded). |
| 6 | frontend/src/pages/Rooms.jsx | After booking, the list refresh cleared the "Booking #… confirmed" message, so the guest never saw it. | `search()` takes `keepDone` so the refresh after a booking keeps the message. |
| 7 | backend/ai_services/chatbot.py + tests.py | Rule-based chatbot ignored the room type: "Is a deluxe room free…" offered a Standard room. | Detects the category named in the message (from the database). It offers that type, or offers nothing if it is full. Also passes it to the recommender. 2 tests added. |
| 8 | backend/analytics/views.py + tests.py | "Arrivals today" counted only CONFIRMED reservations, so it dropped to 0 once reception checked the guest in. Same for departures. | Counts all of today's arrivals/departures whatever their processing status. 1 test added. |
| 9 | frontend/src/pages/Dashboard.jsx | Forecast caption said "units are those of the training data" twice. | Removed the hard-coded copy; the API disclaimer remains. |
| 10 | frontend/package.json, package-lock.json | `npm audit`: react-router (high: open redirect, ReDoS) and vite/esbuild (dev server). | Upgraded react-router-dom 6 → 7.18.7, vite 5 → 8.4.3, @vitejs/plugin-react 4 → 6.3.1. 0 vulnerabilities; UI re-tested. |
| 11 | datasets/bookings/SOURCE.md (new), .gitignore | Real dataset had no recorded source. | Source, citation, checksum and download command. The CSV stays out of git. |
| 12 | documentation/TEST_REPORT.md, README.md, VIVA_NOTES.md | Several items were marked NOT DONE. | Filled in with today's results. |
