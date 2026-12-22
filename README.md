# HotelAI — AI-Powered Hotel Management System

A full-stack hotel management web application built with **React (Vite)**, **Django REST Framework**, and **MySQL 8** (with optional **SQLite** for quick local setup). It includes role-based access control, double-booking prevention using database row locks, manual payment/invoicing workflows, and four AI modules:

- **AI Chatbot (Controlled Tools)** — answers hotel policy questions, checks live availability, recommends rooms, and proposes bookings for customer confirmation. Uses OpenAI when `OPENAI_API_KEY` is configured and automatically falls back to a rule-based assistant otherwise.
- **Room Recommender (Rule-Based Weighted Scoring)** — ranks only *verified-available* rooms by budget, room type, facilities, capacity, and booking history/profile preference.
- **Revenue Forecasting (ML)** — compares a naive weekday baseline against Linear Regression and Random Forest on daily arrival revenue (chronological 80/20 split).
- **Review Sentiment Analysis (NLP)** — TF-IDF + Logistic Regression classifier (`POSITIVE` / `NEUTRAL` / `NEGATIVE`) trained on review text, with graceful `UNCLASSIFIED` fallback if no model file is present.

---

## Roles & Features

| Role | What they can do |
|---|---|
| **Guest (`CUSTOMER`)** | Register, search/recommend available rooms, book rooms, chat with the AI assistant (confirm-before-booking), view/cancel own bookings, view own invoices, submit and view own reviews. |
| **Receptionist (`RECEPTIONIST`)** | View dashboard stats, search rooms and book on behalf of guests, check guests in/out, cancel bookings, generate invoices, record manual payments (`Cash`, `bKash`, `Nagad`, `Rocket`, `Bank`, `Card POS slip`, `Other mobile banking`), refund payments. |
| **Manager (`MANAGER`)** | View dashboard KPIs, revenue forecasts and held-out model metrics, review sentiment breakdown and complaint terms, view reservations and look up customers. |
| **Administrator (`ADMIN`)** | Full access including user/role management, room categories, rooms (including maintenance status), and Django Admin (`/admin/`). |

---

## Tech Stack

- **Backend:** Python 3.12+ (3.14 tested), Django 5.2, Django REST Framework, SimpleJWT, django-cors-headers, django-filter, mysqlclient, python-dotenv
- **ML / AI:** scikit-learn, pandas, numpy, joblib, OpenAI SDK (optional)
- **Frontend:** React 18, Vite 8, React Router 7, Axios, Recharts
- **Database:** MySQL 8 (recommended / required for concurrency tests) or SQLite (quick local testing)

---

## Project Structure

```text
hotel-ai/
├── backend/                  Django REST Framework API
│   ├── config/               settings, root URLs, WSGI/ASGI
│   ├── core/                 home & health-check endpoints, test helpers
│   ├── accounts/             custom User model + roles, JWT auth, permissions, customer lookup
│   ├── rooms/                RoomCategory, Room
│   ├── reservations/         booking rules, overlap checks, row-locked transactions, concurrency tests
│   ├── payments/             Invoice, Payment, billing math, reference validation
│   ├── reviews/              Review model + automatic sentiment classification on save
│   ├── analytics/            dashboard KPIs endpoint
│   ├── ai_services/          chatbot.py, recommender.py, revenue.py, sentiment.py, synthetic.py, CLI commands
│   ├── .env.example          backend environment template
│   └── requirements.txt      pinned Python dependencies
├── frontend/                 React + Vite web app
│   ├── src/                  pages, components, AuthContext, Axios API service, styles
│   ├── .env.example          frontend environment template
│   └── package.json
├── database/
│   ├── hotel_ai_mysql_setup.sql       MySQL 8 database, user, and grant template
│   └── hotel_ai_schema_reference.sql  MySQL 8 DDL reference (docs/ERD only)
├── datasets/                 CSV datasets (synthetic & downloaded real CSVs are git-ignored)
│   └── bookings/SOURCE.md    source, checksum, and download command for real booking dataset
├── ml_models/                trained `.joblib` models and `_metrics.json` files (git-ignored)
├── documentation/            architecture, ERD, test report, changelog, viva notes
├── HANDOVER.md               concise handover summary
└── README.md
```

---

## Prerequisites

- **Python 3.12+** (3.14 tested)
- **Node.js 20.19+** and **npm** (required for Vite 8)
- **Git**
- **Database:**
  - *Quick start:* nothing extra — use built-in **SQLite**
  - *Full setup:* **MySQL 8** (local install or Docker)

---

## Quick Start (Clone & Run)

```bash
git clone https://github.com/<YOUR_USERNAME>/<YOUR_REPO_NAME>.git
cd <YOUR_REPO_NAME>
```

### Step 1 — Set up the Database (choose Option A or Option B)

#### Option A: SQLite (fastest — no MySQL required)
Skip to Step 2 and set `DB_ENGINE=sqlite` in `backend/.env`.

#### Option B: MySQL 8 (recommended — enables row-lock concurrency tests)

**Using Docker:**
```bash
docker run -d --name hotel-ai-mysql \
  -p 127.0.0.1:3306:3306 \
  -e MYSQL_ROOT_PASSWORD=REPLACE_ROOT_PW \
  -e MYSQL_DATABASE=hotel_ai_db \
  -e MYSQL_USER=hotel_user \
  -e MYSQL_PASSWORD=REPLACE_DB_PW \
  -v hotel-ai-mysql-data:/var/lib/mysql \
  mysql:8.4 --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci

docker exec hotel-ai-mysql mysql -uroot -pREPLACE_ROOT_PW \
  -e "GRANT ALL PRIVILEGES ON \`test\\_hotel\\_ai\\_db\`.* TO 'hotel_user'@'%';"
```

Wait until `docker logs hotel-ai-mysql` prints `ready for connections ... port: 3306`.

**Using a local MySQL 8 installation (Workbench / DBeaver):**
Open [database/hotel_ai_mysql_setup.sql](database/hotel_ai_mysql_setup.sql), replace `REPLACE_WITH_STRONG_PASSWORD` with your own password, and execute the **entire script** as `root` (in DBeaver use `Alt+X`).

> **Note:** Do **not** run `database/hotel_ai_schema_reference.sql` before migrating — it is for documentation/ERD review only. Django migrations create all tables cleanly.

---

### Step 2 — Set up & Run the Backend (Terminal 1)

Make sure you run all `manage.py` commands from the **`backend/`** directory.

**Windows (PowerShell):**
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
# If blocked: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

**Git Bash (Windows) / macOS / Linux:**
```bash
cd backend
python -m venv venv
# Windows Git Bash:
source venv/Scripts/activate
# macOS / Linux:
# source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

Open `backend/.env` and update:
- `SECRET_KEY=` → paste the generated key *(wrap in single quotes if it contains `$`)*
- `DB_ENGINE=` → `sqlite` (Option A) or `mysql` (Option B)
- If using MySQL: set `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`
- *(Optional)* `OPENAI_API_KEY=` → leave empty for rule-based chatbot mode, or add your key for LLM mode
- *(Optional)* `HOTEL_TAX_RATE=0.10` → adjust tax rate (decimal fraction)
- *(Optional)* `CORS_ALLOWED_ORIGINS=` → defaults to `http://localhost:5173,http://127.0.0.1:5173`

Run checks and database migrations:
```bash
python manage.py check
python manage.py migrate
```

*(Optional)* Create your own admin account (automatically assigned role `ADMIN`):
```bash
python manage.py createsuperuser
```

---

### Step 3 — Generate Data, Train AI Models & Seed Demo Data

> **Order matters:** `train_sentiment` must run **before** `seed_demo`. Otherwise demo reviews are saved as `UNCLASSIFIED` and the dashboard sentiment panel stays empty.

```bash
python manage.py make_synthetic_data
python manage.py train_sentiment --csv ../datasets/reviews/synthetic_reviews.csv --data-source synthetic
python manage.py train_revenue --csv ../datasets/bookings/synthetic_bookings.csv --data-source synthetic
python manage.py seed_demo
```

If you accidentally ran `seed_demo` before `train_sentiment`, fix it with:
```bash
python manage.py shell -c "from reviews.models import Review; Review.objects.filter(is_synthetic=True).delete()"
python manage.py seed_demo
```

**Training on the real Hotel Booking Demand dataset (optional):**
See [datasets/bookings/SOURCE.md](datasets/bookings/SOURCE.md) for the citation, checksum, and download command, then run:
```bash
python manage.py train_revenue --csv ../datasets/bookings/hotel_bookings.csv --hotel "City Hotel" --data-source real
```

**Training sentiment on a real review dataset (optional):**
```bash
python manage.py train_sentiment --csv ../datasets/reviews/<your_file>.csv --text-col <text_col> --rating-col <rating_col> --data-source real
```

Start the backend server:
```bash
python manage.py runserver
```

- Home info JSON: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/api/health/`
- Django Admin: `http://127.0.0.1:8000/admin/`

---

### Step 4 — Set up & Run the Frontend (Terminal 2)

```bash
cd frontend
cp .env.example .env      # PowerShell: Copy-Item .env.example .env
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

> Port `5173` is strict (`strictPort: true` in `frontend/vite.config.js`) so Vite matches the backend's CORS allowlist. Free port `5173` if another app is using it.

---

## Demo Accounts (created by `seed_demo`)

Password for all demo accounts: **`DemoPass#2026`** *(for local demo use only — never use in production)*

| Role | Username(s) |
|---|---|
| Administrator | `admin1` |
| Manager | `manager1` |
| Receptionist | `reception1` |
| Customer / Guest | `customer1`, `customer2`, `customer3` |

---

## Key API Endpoints

| Area | Endpoint | Access |
|---|---|---|
| Core | `GET /`, `GET /api/health/` | Public |
| Auth | `POST /api/auth/register/`, `POST /api/auth/login/`, `POST /api/auth/refresh/` | Public |
| Profile | `GET / PATCH /api/auth/me/` | Authenticated |
| Customers | `GET /api/customers/?search=<q>` | Staff |
| Users | `CRUD /api/users/` | Admin |
| Rooms | `GET /api/room-categories/`, `GET /api/rooms/`, `GET /api/rooms/available/` | Authenticated (write: Admin) |
| Reservations | `GET / POST /api/reservations/`, `POST /api/reservations/<id>/cancel/` | Owner / Staff |
| Front desk | `POST /api/reservations/<id>/check-in/`, `POST /api/reservations/<id>/check-out/` | Reception / Admin |
| Billing | `GET / POST /api/reservations/<id>/invoice/`, `GET / POST /api/payments/`, `POST /api/payments/<id>/refund/` | Read: Owner/Staff · Write: Reception/Admin |
| Reviews | `GET / POST /api/reviews/` | Owner / Staff |
| Analytics | `GET /api/analytics/dashboard/` | Staff |
| AI | `POST /api/ai/recommend/`, `POST /api/ai/chat/`, `POST /api/ai/sentiment/predict/` | Authenticated |
| AI (Manager) | `GET /api/ai/revenue/forecast/?days=14`, `GET /api/ai/revenue/metrics/`, `GET /api/ai/sentiment/summary/` | Manager / Admin |

---

## Testing & Verification

**Backend tests** (inside `backend/` with `venv` active):
```bash
python manage.py test -v 2
```
- On **SQLite**, the 2 MySQL row-lock concurrency tests (`reservations/test_concurrency.py`) are automatically skipped.
- On **MySQL 8**, all **98 tests** run (including 10-thread simultaneous double-booking tests).

**Frontend production build** (inside `frontend/`):
```bash
npm run build
```

**Django deployment check** (inside `backend/`):
```bash
python manage.py check --deploy
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `can't open file '.../manage.py'` | Run `cd backend` before any `python manage.py ...` command. |
| `SECRET_KEY is missing from .env` | Copy `backend/.env.example` to `backend/.env` and set `SECRET_KEY`. |
| `MySQLdb.OperationalError (2002): Can't connect` | Start MySQL Server (or Docker), or switch `DB_ENGINE=sqlite` in `backend/.env` for quick testing. |
| `Public Key Retrieval is not allowed` (DBeaver/JDBC) | Edit connection → Driver properties → set `allowPublicKeyRetrieval=true` (and `useSSL=false` for local non-SSL dev). |
| `Access denied for user ... (using password: YES)` | Verify the user/host/password exist in MySQL and match `backend/.env`. Run `database/hotel_ai_mysql_setup.sql` as `root` (in DBeaver use `Alt+X` to run the *whole* script, not `Ctrl+Enter`). |
| `SQL Error [1410]: You are not allowed to create a user with GRANT` | The `CREATE USER` line was skipped before `GRANT`. Execute the entire script from top to bottom. |
| `'FLUSH PRIVILEGES' is deprecated` | Harmless warning in newer MySQL releases — `CREATE USER`, `ALTER USER`, and `GRANT` take effect automatically. |
| `mysqlclient` fails to install on Windows | Install Python 3.12+ (wheels are available on PyPI for recent versions) or Microsoft C++ Build Tools / MySQL Connector C. |
| Dashboard says `"No analysed reviews yet"` | `seed_demo` ran before `train_sentiment`. Run the repair command in Step 3. |
| Frontend shows `"Cannot reach the server"` | Make sure the backend is running on `http://127.0.0.1:8000` and the frontend is running on `http://localhost:5173`. |
| `npm run dev` fails because port 5173 is in use | Stop the process using port `5173` (strict port matches backend CORS). |

---

## Current Verification & Known Limitations

Detailed evidence lives in [documentation/TEST_REPORT.md](documentation/TEST_REPORT.md) and [documentation/CHANGES_MADE.md](documentation/CHANGES_MADE.md).

- **Verified:** Backend automated tests pass on SQLite (96/96 active, 2 MySQL-only skipped) and previously passed on MySQL 8.4 (90/90 before the latest 8 regression tests were added). Frontend production build passes cleanly with Vite 8.
- **Revenue model:** Trained on real *Hotel Booking Demand* data (City Hotel); beats the naive baseline on RMSE (`6565` vs `8287`) but has low `R² ≈ 0.03`, so treat forecasts as experimental.
- **Sentiment model:** Trained on **synthetic** text only until retrained on a real review dataset.
- **Payments:** Recorded **manually** by reception from receipt/transaction IDs. No live payment gateway (bKash/Nagad/SSLCommerz/Stripe) is connected.
- **OpenAI chatbot:** Tested with a fake client only; set your own `OPENAI_API_KEY` to test the live provider. Without a key, rule-based mode works automatically.

---

## Security Notes

- Never commit `.env`, `db.sqlite3`, `ml_models/*.joblib`, or real datasets (all are listed in `.gitignore`).
- Change `DemoPass#2026` and all placeholder passwords before any public deployment.
- When deploying behind HTTPS with `DEBUG=False`, configure `SECURE_HSTS_SECONDS`, `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, and `CORS_ALLOWED_ORIGINS`.
