# Architecture, ERD and flows (matches the implemented code)

## High-level architecture
```mermaid
flowchart LR
  U[Customer / Receptionist / Manager / Admin] --> R[React frontend :5173]
  R -- REST + JWT --> D[Django REST Framework :8000]
  D --> A[Auth + role permissions]
  D --> B[Business services: reservations, payments]
  B --> M[(MySQL)]
  D --> AI[ai_services]
  AI --> B
  AI --> ML[(joblib models: revenue, sentiment)]
  AI -. optional .-> L[LLM API]
```
Rule: AI code can only READ availability through `reservations.services`; only the booking API creates reservations.

## ERD (implemented tables)
```mermaid
erDiagram
  USER ||--o{ RESERVATION : makes
  ROOM_CATEGORY ||--o{ ROOM : classifies
  ROOM ||--o{ RESERVATION : booked_in
  RESERVATION ||--o| INVOICE : billed_by
  RESERVATION ||--o{ PAYMENT : paid_by
  USER ||--o{ PAYMENT : records
  USER ||--o{ REVIEW : writes
  RESERVATION |o--o{ REVIEW : about
  USER { int id PK  string username  string role  json preferences }
  ROOM_CATEGORY { int id PK  string name UK  decimal base_price  int capacity  json facilities }
  ROOM { int id PK  string number UK  int category_id FK  string status }
  RESERVATION { int id PK  int user_id FK  int room_id FK  date check_in  date check_out  int guests  string status  decimal total_price }
  INVOICE { int id PK  int reservation_id FK_UK  string number UK  decimal subtotal  decimal tax  decimal total }
  PAYMENT { int id PK  int reservation_id FK  decimal amount  string method  string status  int recorded_by_id FK }
  REVIEW { int id PK  int user_id FK  int reservation_id FK  int rating  text text  string sentiment  bool is_synthetic }
```
Constraints in the database: `check_out > check_in`, `payment.amount > 0`, unique room number / invoice number.
Not implemented (deliberately cut for the deadline): employees, housekeeping, notifications, services/service-requests, chatbot session tables.
Normalisation: tables are in 3NF; derived values (nights, balance) are computed, not stored; `Reservation.total_price` is stored on purpose as a price snapshot.

## Double-booking rule
Overlap if `ExistingStart < NewEnd AND ExistingEnd > NewStart` among CONFIRMED/CHECKED_IN stays. Back-to-back stays are allowed. `create_reservation` runs in `transaction.atomic` and locks the room row with `select_for_update`.

## Booking sequence
```mermaid
sequenceDiagram
  participant C as Customer (React)
  participant API as DRF /reservations
  participant S as services.create_reservation
  participant DB as MySQL
  C->>API: POST room, dates, guests (JWT)
  API->>S: validated data
  S->>DB: BEGIN; lock room row
  S->>DB: overlap query
  alt overlap
    S-->>API: ValidationError
    API-->>C: 400 with reason
  else free
    S->>DB: INSERT reservation; COMMIT
    API-->>C: 201 confirmed + total
  end
```

## Chatbot sequence
User message -> `/api/ai/chat/` -> (LLM with allow-listed tools OR rule-based) -> tools call services -> reply (+ optional proposal) -> UI shows Confirm -> normal booking API.

## API list
| Method + path | Who |
|---|---|
| POST auth/register/, auth/login/, auth/refresh/ ; GET/PATCH auth/me/ | public / logged in |
| GET customers/?search= | staff |
| CRUD users/ | admin |
| GET room-categories/, rooms/, rooms/available/ ; write | read: all, write: admin |
| GET/POST reservations/, POST reservations/{id}/cancel/ | owner or staff |
| POST reservations/{id}/check-in/, check-out/ | admin, receptionist |
| GET/POST reservations/{id}/invoice/ | GET owner/staff, POST front desk |
| GET/POST payments/, POST payments/{id}/refund/ | read: owner/staff, write: front desk |
| GET/POST reviews/ | owner (staff read all) |
| GET analytics/dashboard/ | staff |
| POST ai/recommend/, ai/chat/, ai/sentiment/predict/ | logged in |
| GET ai/revenue/forecast/, ai/revenue/metrics/, ai/sentiment/summary/ | manager, admin |
