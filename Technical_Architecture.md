# Price Alerts — Technical Architecture

## 1. Current status

The backend implements account management, secure password reset, role-protected administrator user management, user-owned product watches, eBay US price checks, saved price history, in-app target-price alerts, dashboard summaries, and derived store summaries. The Dashboard, Products, Stores, Price History, and Alerts views use authenticated API data. Email and browser-push delivery code is implemented but requires live verification. A one-shot price-check worker uses a PostgreSQL advisory lock to prevent overlapping runs; production scheduler configuration remains a deployment task.

## 2. Current system

```mermaid
flowchart LR
    Browser["Vue 3 / Vite UI<br/>authentication, products, history and alerts"]
    Client["Swagger UI or API client"]
    API["FastAPI<br/>/api/v1"]
    Schema["Pydantic schemas"]
    Service["Auth, watch, price-check<br/>and alert services"]
    Dashboard["Dashboard and store summary API"]
    Admin["Admin-only user API"]
    Provider["eBay Browse API"]
    Scheduler["Production scheduler to configure<br/>every 2 hours, no overlap"]
    Worker["One-shot price-check worker"]
    DBSession["SQLAlchemy session"]
    DB[("PostgreSQL")]

    Browser --> API
    Client --> API
    API --> Schema
    API --> Service
    API --> Dashboard
    API --> Admin
    Service --> Provider
    Service --> DBSession
    DBSession --> DB
    Scheduler --> Worker
    Worker --> Service
```

## 3. Backend responsibilities

- `app/main.py` creates the FastAPI application, registers API routers under `/api/v1`, and creates ORM tables during application startup.
- `app/api/auth.py` maps HTTP requests to registration and login operations and translates expected failures into HTTP responses.
- `app/api/product_watches.py`, `app/api/price_checks.py`, and `app/api/price_alerts.py` expose authenticated watch, price-check, history, and alert operations.
- `app/api/dashboard.py` exposes per-user dashboard aggregates and a read-only store list derived from the user's saved product URLs.
- `app/api/admin_users.py` exposes account CRUD only to active administrators. `app/tasks/bootstrap_admin.py` promotes the configured `ADMIN_EMAIL` account after the operator registers it.
- `app/schemas/auth.py` validates request data and defines response shapes.
- `app/services/` contains authentication, product-watch, eBay price-check, and alert business logic.
- `app/repositories/` contains product-watch, price-observation, and price-alert persistence queries.
- `app/core/security.py` hashes and verifies passwords and signs JWT access tokens.
- `app/core/config.py` loads `backend/.env` without overriding environment variables already set by the process.
- `app/db/session.py` reads `DATABASE_URL`, creates the SQLAlchemy engine, and provides request-scoped database sessions.
- `app/models/` defines users, product watches, price observations, and price alerts.
- `app/tasks/run_price_checks.py` processes active watches once, records failures to the worker log, and uses a PostgreSQL advisory lock to prevent overlapping runs. Deployment must configure exactly one scheduler with a two-hour cadence; the API does not start scheduler tasks.

## 4. Authentication request flow

### Registration

1. `POST /api/v1/auth/register` receives email and password input.
2. Pydantic validates the input.
3. The service checks that the email is not already registered.
4. The password is hashed before persistence.
5. The response includes the new user's public ID and email, not the password hash.

### Login

1. `POST /api/v1/auth/login` receives email and password input.
2. The service looks up the user and verifies the password hash.
3. Invalid credentials produce a generic `401 Unauthorized`.
4. Valid credentials produce a signed JWT with the user's ID as its subject and an expiry.

Protected product and alert endpoints use the shared current-user dependency.

## 5. Data model

The `User` model stores:

| Field | Purpose |
| --- | --- |
| `id` | Primary key |
| `first_name` | User's first name for account display |
| `email` | Unique account email |
| `hashed_password` | Password hash; never the original password |
| `role` | `user` or `admin`, used to protect administrator operations |
| `is_active` | Whether the account may authenticate |
| `avatar_url` | URL path for the user's uploaded profile photo |
| `created_at` | Account creation time |

Product watches belong to users, and price observations belong to watches. A price alert stores a snapshot of the product, observed price, target, currency, and read state so it remains useful if its watch is later deleted. A watch tracks whether its current target has already been reached, suppressing repeat alerts until a check observes a price above target.

## 6. Configuration and data safety

- `DATABASE_URL` and `JWT_SECRET_KEY` are read from the ignored local `backend/.env` file or the process environment.
- Never commit `.env` or paste its values into documentation, logs, screenshots, or issue reports.
- Password hashes are generated with `pwdlib`; JWTs are signed with HS256 and expire after 30 minutes.
- The database URL should use credentials appropriate to the local or deployed database environment.

## 7. Planned architecture extensions

Remaining release work is deployment configuration and verification of scheduled checks, eBay price retrieval, and configured email/browser-push delivery. Additional store providers are a post-MVP extension to prioritize from shopper feedback; the current integration supports eBay US only.
