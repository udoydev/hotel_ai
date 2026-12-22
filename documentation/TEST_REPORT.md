# Test report (evidence)

**Latest run (2026-12-15, Windows 11, Python 3.14, MySQL 8.4.11 in Docker):**
`python manage.py test -v 2` with `DB_ENGINE=mysql`. Result: **90 tests, OK**
(raw output: `test_output_mysql_90_tests.txt`). This includes the 2 MySQL-only concurrency tests.

Earlier run: 85 tests, OK on SQLite in the build sandbox (`test_output_85_tests.txt`). On SQLite the
2 concurrency tests are skipped, because SQLite has no row-level locks.

| Requirement / AC | Covered by (examples) | Status |
|---|---|---|
| FR-001/002, AC-001 login | accounts.AuthTests | Automated pass (MySQL) |
| FR-006, AC-002 unauthorised blocked | test_protected_endpoint_requires_token | Automated pass |
| NFR-001 password hashing | test_password_is_hashed | Automated pass |
| NFR-003/032 role and ownership limits | customer visibility tests, permission tests | Automated pass |
| FR-018/019, AC-005 date rules, overlap | BookingRuleTests (overlap, edges, back-to-back, past, capacity) | Automated pass |
| FR-021/022, AC-006 cancel, check-in/out | BookingRuleTests, FrontDeskTests | Automated pass |
| FR-023..026, AC-007 billing | PaymentTests (tax, partial/full, negative, overpay, refund, bKash/Nagad/Rocket/bank/card reference rules, duplicate transaction ID) | Automated pass |
| FR-028..031 dashboard counts | DashboardTests (incl. checked-in guest still counts as today's arrival) | Automated pass |
| AC-009 recommender only suggests available rooms | RecommenderTests | Automated pass |
| AC-008, AI-005 chatbot cannot invent availability / cannot book | ChatbotRuleBasedTests (incl. offer matches requested room type) | Automated pass |
| AC-013, AI-006 provider failure | ChatbotLLMPathTests (fake client) | Automated pass (fake provider only) |
| AC-010/011 model train, save, load, predict | RevenueTests, SentimentTests | Pass. Revenue also trained on **real** data (below) |
| Chronological split / no leakage | test_chronological_split_has_no_overlap, test_features_use_only_past_data | Automated pass |
| Empty review text safe | SentimentTests, ReviewTests | Automated pass |
| Concurrent double booking (MySQL) | reservations.test_concurrency (10 threads) | **Automated pass on MySQL** (section below) |
| UI manual test | Browser run, checklist below | **Done: 9/9 pass** after 2 fixes |
| Performance (NFR-016) | API timing script (section below) | **Measured**. Compare with your NFR-016 target |
| Security scan | pip-audit, npm audit, `check --deploy` | **Done** (section below) |
| Usability, UAT | - | **NOT DONE. Needs real users** (plan below) |

## Concurrent double booking on MySQL
`reservations/test_concurrency.py`: 10 threads, each with its own database connection, call
`create_reservation()` for the same room at the same moment (released together by a barrier).

| Test | Result with the row lock (`select_for_update`) | Result with the lock removed (control run) |
|---|---|---|
| Same dates, 10 customers | 1 booking succeeds, 9 rejected | **7 of 10 succeed: double booking** |
| Overlapping ranges, 10 customers | No two accepted bookings overlap | Overlapping bookings accepted (e.g. 25-27 and 26-28 Dec) |

The control run (lock temporarily removed, then restored) proves the test can detect the race,
and that the lock is what prevents it.

## Manual UI checklist
Run in a real browser (Brave) against the MySQL database, 2026-12-15.

| ID | Scenario | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| UI-01 | Register new customer, log in | Lands on Find rooms | Account created, redirected to login; after sign-in landed on /rooms | Pass |
| UI-02 | Search rooms with budget 3500 | Standard ranked first, scores + reasons shown | Standard 95/100 "within budget", Deluxe 80.5 and Suite 57 "above your budget" | Pass |
| UI-03 | Book a room, search again same dates | That room no longer offered | Room 101 booked; list refreshed and offered room 102 instead. **Bug found and fixed:** the confirmation message was wiped by the refresh | Pass (after fix) |
| UI-04 | Second customer books overlapping dates, same room | Error message shown | customer1 had room 101 on screen; meanwhile uitest1 booked it for 21-23 Dec; customer1's Book (20-22 Dec) showed "This room is already booked for part of the selected dates." | Pass |
| UI-05 | Assistant: availability question with ISO dates | Server-based list + Confirm card; nothing booked until Confirm | Live list shown; 0 bookings before Confirm, booking #34 after. **Bug found and fixed:** asking for a *deluxe* room offered a Standard room | Pass (after fix) |
| UI-06 | Reception: check in, generate invoice, record partial then full payment | Status and balance update | Checked in, invoice INV-20261215-00035 ৳6,600 (incl. ৳600 tax); ৳3,000 bKash then partial; ৳3,600 cash then paid, payment form hidden | Pass |
| UI-07 | Customer opens /dashboard | Redirected away | Redirected to /rooms | Pass |
| UI-08 | Manager dashboard | Forecast chart with data-source label, sentiment bars | Forecast line, held-out metrics table (data: real), sentiment bars with synthetic warning. "Arrivals today" fixed (see below) | Pass |
| UI-09 | Reception records a bKash payment without transaction ID | Error shown; with ID it saves | Blocked by the required field ("Please fill out this field."); with an ID, "Payment recorded." Server-side rejection covered by PaymentTests | Pass |

Also checked after the dependency upgrade (React Router 7, Vite 8): navigation links, role redirects,
unknown URL redirect, booking confirmation, My bookings list. No console errors.

### Bugs found by the UI test and fixed
1. **Booking confirmation never shown** (`frontend/src/pages/Rooms.jsx`): after a successful booking the
   list refresh cleared the success message, so the guest saw no confirmation.
2. **Chatbot ignored the requested room type** (`backend/ai_services/chatbot.py`, rule-based mode): "Is a
   deluxe room free..." produced a Confirm card for a Standard room. It now offers the requested type, or
   says that type is not free and offers no card. 2 regression tests added.
3. **"Arrivals today" dropped to 0 after check-in** (`backend/analytics/views.py`): it counted only
   not-yet-checked-in reservations. It now counts all of today's arrivals and departures. 1 test added.
4. The forecast caption repeated "units are those of the training data" (`Dashboard.jsx`).

## Real-data results (revenue forecasting)
Dataset: Hotel Booking Demand (Antonio, de Almeida & Nunes, 2019), City Hotel, 79,330 bookings,
July 2015 to August 2017. Source and checksum: `datasets/bookings/SOURCE.md`.
Chronological split, last 20% of days held out:

| Model | MAE | RMSE | R² |
|---|---|---|---|
| Baseline: same weekday last week | 6829.99 | 8286.56 | -0.5454 |
| **Linear regression (selected)** | **5112.33** | **6564.93** | **0.0301** |
| Random forest | 6159.48 | 7793.58 | -0.367 |

How to report this honestly: linear regression beats the naive baseline (RMSE 20.8% lower, MAPE 18.9%
vs 25.7% on non-zero days), but R² is close to 0, so it explains almost none of the day-to-day variation.
The random forest does worse than the linear model on the held-out period, which points to overfitting.
Revenue is in the dataset's units (ADR × nights, euros), not taka. The forecast continues from the end
of the data (Sept 2017), not from today.

**Sentiment model:** still trained on synthetic text only. No real review dataset has been chosen yet,
so the sentiment accuracy below is not a real result.

## Performance (NFR-016)
`runserver` dev server on the laptop, MySQL 8.4 in Docker, warm cache. Sequential requests unless noted.

| Endpoint | n | Median ms | p95 ms | Max ms |
|---|---|---|---|---|
| GET /health/ | 50 | 2.3 | 3.4 | 5.9 |
| POST /auth/login/ | 50 | 531.5 | 685.1 | 947.2 |
| POST /ai/recommend/ | 50 | 16.2 | 19.0 | 29.5 |
| POST /ai/chat/ (rule-based) | 20 | 25.3 | 44.5 | 65.2 |
| GET /analytics/dashboard/ | 50 | 42.1 | 62.4 | 141.0 |
| GET /ai/revenue/forecast/ (14 days) | 50 | 66.2 | 72.9 | 84.5 |
| POST /ai/recommend/, 10 concurrent clients, 100 requests | 100 | 82.7 | 99.7 | 116 req/s |

Login is slow on purpose: password hashing (PBKDF2) is meant to be expensive. The chatbot rate limit
(30 messages/min per user) returned HTTP 429 during the test, as designed. The OpenAI path was not
measured. These numbers come from a development server, not a production deployment.

## Security scan
| Check | Result |
|---|---|
| `pip-audit -r requirements.txt` | No known vulnerabilities |
| `npm audit` (before) | 4 findings: react-router (high: open redirect, ReDoS), vite/esbuild (high/moderate, dev server only) |
| `npm audit` (after upgrading to react-router-dom 7.18.7, vite 8.4.3, @vitejs/plugin-react 6.3.1) | **0 vulnerabilities**. UI re-tested |
| `manage.py check --deploy` (DEBUG=False) | 4 warnings, all HTTPS-only settings: SECURE_HSTS_SECONDS, SECURE_SSL_REDIRECT, SESSION_COOKIE_SECURE, CSRF_COOKIE_SECURE. Set them when deploying behind HTTPS; they would break local http:// development |
| Rate limits | Chatbot 30/min, registration 20/hour (seen working: HTTP 429) |

## Usability and UAT (not done: plan)
These need real people, so they could not be done here. Suggested plan for the report: 5 participants
(2 guests, 2 reception staff, 1 manager), each completes the UI-01..UI-09 tasks unaided. Record task
success, time on task and errors, then the 10-question System Usability Scale (SUS) questionnaire.
Report the mean SUS score (68 is the usual "average" benchmark).

## Synthetic pipeline check (NOT evidence of real performance)
Revenue (synthetic bookings, chronological hold-out): baseline RMSE 2515.24; linear regression RMSE 1976.37 (R2 0.3324); random forest RMSE 2059.21 (R2 0.2752). Sentiment (synthetic text): accuracy 0.9944 vs majority baseline 0.3333 - inflated because the text is templated.
