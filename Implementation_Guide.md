# Price Alerts — Implementation Guide

This guide covers the current local development setup. Product watches, eBay US price checks, price history, and notifications are implemented. The API does not start a scheduler; run the one-shot worker from a single external scheduler.

## Prerequisites

- Python 3.12 recommended
- PostgreSQL running locally or reachable through a connection URL
- Node.js and npm for the Vue frontend

## 1. Create and activate a Python environment

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

In macOS/Linux shells, activate with:

```sh
source .venv/bin/activate
```

## 2. Configure the backend

Create `backend/.env` locally. Do not commit it. The configuration loader reads this file from the backend directory.

For the frontend, copy `frontend/.env.example` to `frontend/.env` and set `VITE_API_BASE_URL`.

```dotenv
DATABASE_URL=postgresql+psycopg://<username>:<password>@localhost:5432/price_alerts
JWT_SECRET_KEY=<generate-a-unique-random-value>
ADMIN_EMAIL=<email-for-the-first-administrator>
EBAY_CLIENT_ID=<eBay-production-app-client-id>
EBAY_CLIENT_SECRET=<eBay-production-app-client-secret>
SMTP_HOST=<smtp-host>
SMTP_PORT=587
SMTP_USERNAME=<smtp-username>
SMTP_PASSWORD=<smtp-password>
SMTP_FROM=<from-address>
SMTP_USE_TLS=true
VAPID_PUBLIC_KEY=<base64url-vapid-public-key>
VAPID_PRIVATE_KEY=<base64url-vapid-private-key>
VAPID_SUBJECT=mailto:admin@example.com
FRONTEND_URL=http://127.0.0.1:5173
```

Generate a JWT secret locally, then paste the generated output into `.env`:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Replace the database URL placeholders with credentials for your local PostgreSQL instance. The database itself must exist before starting the API; the application creates its tables at startup.

Create a production application in the eBay Developer Program and set its Client ID and Client Secret in `backend/.env`. The price-check API uses eBay US; never commit these credentials.

For an existing database, apply the SQL files in `backend/migrations/` in order before starting the updated API. Migration `0009_add_user_roles_and_active_status.sql` adds the account role and active state used by administrator management.

To bootstrap the first administrator, register the intended account normally, set `ADMIN_EMAIL` to that account's address in `backend/.env`, then run this command from `backend`:

```powershell
python -m app.tasks.bootstrap_admin
```

The command promotes only the existing account matching `ADMIN_EMAIL`; public registration never grants administrator access. Keep database and environment access restricted. Local avatar files are stored under `backend/uploads/avatars/` and served by the API. This local filesystem storage is intended for development; use durable object storage when deploying, since local app files may not persist across deployments or instances.

## 3. Start the backend

From the repository root:

```powershell
Set-Location backend
uvicorn app.main:app --reload
```

The API base URL is `http://127.0.0.1:8000`. Interactive API documentation is at `http://127.0.0.1:8000/docs`. The backend allows the local Vite origins by default; set `FRONTEND_ORIGINS` to a comma-separated list when serving the frontend from another origin.

### Current authentication endpoints

Register:

```http
POST /api/v1/auth/register
Content-Type: application/json
```

```json
{
  "first_name": "Arafat",
  "email": "shopper@example.com",
  "password": "a-local-test-password"
}
```

Login:

```http
POST /api/v1/auth/login
Content-Type: application/json
```

```json
{
  "email": "shopper@example.com",
  "password": "a-local-test-password"
}
```

Successful login returns an `access_token` and `token_type`. The frontend registration and sign-in forms use these endpoints; after registration, the form flips to sign in.

Password recovery is available from the sign-in form:

```http
POST /api/v1/auth/password-reset/request
Content-Type: application/json

{"email":"shopper@example.com"}
```

The request endpoint always returns a generic success response. If the account exists and SMTP is configured, it receives a one-time reset link that expires after 30 minutes.

```http
POST /api/v1/auth/password-reset/confirm
Content-Type: application/json

{"token":"<reset-token>","new_password":"a-new-local-password"}
```

The registration form collects a first name. Existing users can add or update theirs in Settings; the authenticated profile endpoint returns the saved name.

Update the signed-in user's first name with `PATCH /api/v1/auth/me` and a JSON body such as `{"first_name":"Arafat"}`.

Authenticated users can upload a JPEG, PNG, or WebP profile photo (up to 5 MB) from Settings. The API validates and re-encodes the image before storing it.

```http
PUT /api/v1/auth/me/avatar
Authorization: Bearer <access_token>
Content-Type: multipart/form-data
```

Send the image as the `file` form field. The response includes the updated user and its `avatar_url`.

### Product watches and eBay price checks

Signed-in users can create, edit, pause, resume, list, and delete their own product watches using URLs from any store. Manual price checks currently support eBay US listings only; other stores can be saved but cannot be checked automatically until a provider is added.

Request a price check:

```http
POST /api/v1/watches/{watch_id}/price-check
Authorization: Bearer <access_token>
```

The response contains the observed price, currency, source, and observation time. Each successful check is saved to price history, which can be retrieved with:

```http
GET /api/v1/watches/{watch_id}/price-history
Authorization: Bearer <access_token>
```

Manual checks and price history are available from the Products and Price History pages. When a check reaches or falls below the target, an in-app alert is created. Duplicate alerts are suppressed until a later check shows a price above the target. Alerts can be read, unread, and dismissed from the dashboard. Email and browser push delivery code is available, but requires credentials and end-to-end verification before relying on it in production.

For an existing database, apply the SQL files in `backend/migrations/` in numeric order. Notification setup requires `0006_add_notification_preferences.sql` and `0007_create_push_subscriptions.sql`; administrator management also requires `0009_add_user_roles_and_active_status.sql`.

The alerts API is authenticated:

```http
GET /api/v1/alerts
PATCH /api/v1/alerts/{alert_id}
Content-Type: application/json

{"is_read": true}
```

`PATCH /api/v1/alerts/read-all` marks all of the signed-in user's alerts as read. `DELETE /api/v1/alerts/{alert_id}` dismisses one alert.

### Run scheduled price checks

The worker processes active watches once, records successful prices, writes failures to `backend/logs/price-checks.log`, and exits with a non-zero status if any check fails. Failed watches are retried on the next scheduled run. On PostgreSQL, the worker takes a session-level advisory lock; if another run is active, the overlapping invocation logs that it was skipped and exits without checking products.

Run one batch manually from the backend directory:

```powershell
python -m app.tasks.run_price_checks
```

The API deliberately does not run scheduled jobs in its lifespan. Schedule this command every 2 hours using exactly one scheduler for the deployment. On Windows Task Scheduler, set the program to the project's Python executable, arguments to `-m app.tasks.run_price_checks`, start-in directory to `backend`, and set **If the task is already running** to **Do not start a new instance**. In deployment, use one cron/job-scheduler entry. The PostgreSQL advisory lock also prevents overlapping worker runs across processes and replicas; do not schedule duplicate copies unnecessarily.

## 4. Run backend tests

From the `backend` directory:

```powershell
python -m pytest tests -q
```

### Optional local load test (Locust)

This initial scenario repeatedly calls only the read-only API root endpoint. It measures basic local API serving capacity, not database-backed shopper routes. Run load tests only against your own local or authorized test environment; do not point this scenario at production.

From the `backend` directory, install the optional Locust dependency and run 500 simulated users for 45 seconds, ramping up at 50 users per second:

```powershell
python -m pip install -r requirements-loadtest.txt
python -m locust -f locustfile.py --headless --users 500 --spawn-rate 50 --run-time 45s
```

Review request rate, failure count/rate, and median/P95/P99 response times. As an initial user-facing API guideline, teams often investigate P95 above 500 ms, P99 above 1 second, or error rates above 1%; these are starting thresholds, not universal guarantees. Record server CPU and memory as well, and define final service objectives from the expected workload.

## 5. Start the frontend

In a second terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

Vite prints the local frontend URL when it starts. The authentication form uses `http://127.0.0.1:8000` by default; set `VITE_API_BASE_URL` when the API is hosted elsewhere.

## Troubleshooting

- **`DATABASE_URL environment variable must be set`:** check that `backend/.env` exists and contains a valid `DATABASE_URL`.
- **Database connection error:** make sure PostgreSQL is running, the database exists, and the URL credentials are correct.
- **`JWT_SECRET_KEY environment variable must be set`:** check that `backend/.env` contains a non-empty `JWT_SECRET_KEY`, then restart the backend.
- **eBay price checks return `503`:** check that `backend/.env` contains the production `EBAY_CLIENT_ID` and `EBAY_CLIENT_SECRET`, then restart the backend.
- **Do not commit `.env`:** it contains local credentials and must remain ignored by Git.
