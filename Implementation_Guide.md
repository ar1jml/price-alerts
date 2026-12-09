# Price Alerts - Implementation Guide

This guide describes local setup, development commands, testing, worker operation, and deployment considerations for the current implementation.

## 1. Prerequisites

- Python 3.12 recommended
- PostgreSQL 14 or later recommended
- Node.js 20 or later and npm
- eBay Developer credentials for live provider checks
- SMTP credentials for password-reset and email delivery
- VAPID keys for browser-push delivery

## 2. Backend setup

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

For macOS/Linux:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
```

Create a local environment file:

```powershell
Copy-Item backend\.env.example backend\.env
```

Set at minimum:

```dotenv
DATABASE_URL=postgresql+psycopg://<username>:<password>@localhost:5432/price_alerts
JWT_SECRET_KEY=<long-random-secret>
FRONTEND_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Generate a JWT secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Do not commit `backend/.env`. Keep database credentials and notification/provider secrets outside source control.

The application creates ORM tables at startup, but existing deployments should apply SQL migrations explicitly. Migration files are numbered and must be executed in order:

```text
backend/migrations/0001_add_user_avatar_url.sql
backend/migrations/0002_add_user_first_name.sql
...
backend/migrations/0009_add_user_roles_and_active_status.sql
```

Migration `0009` adds the role and active-state fields used by administrator authorization.

## 3. Administrator bootstrap

Register the intended account through the API or frontend, set `ADMIN_EMAIL` in `backend/.env`, then run:

```powershell
Set-Location backend
python -m app.tasks.bootstrap_admin
```

The command promotes only the account matching `ADMIN_EMAIL`. Public registration does not grant administrator access.

## 4. Run the backend

```powershell
Set-Location backend
uvicorn app.main:app --reload
```

- API: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- API root: `http://127.0.0.1:8000/`

The API is served under `/api/v1`.

## 5. Run the frontend

Create `frontend/.env`:

```powershell
Copy-Item frontend\.env.example frontend\.env
```

Default value:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Install and start:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open the URL printed by Vite, normally `http://127.0.0.1:5173`.

## 6. Main API areas

### Authentication

```http
POST /api/v1/auth/register
POST /api/v1/auth/login
GET /api/v1/auth/me
PATCH /api/v1/auth/me
POST /api/v1/auth/password-reset/request
POST /api/v1/auth/password-reset/confirm
PUT /api/v1/auth/me/avatar
```

Login returns an access token. Protected requests use:

```http
Authorization: Bearer <access_token>
```

### Product watches and price checks

```http
POST /api/v1/watches
GET /api/v1/watches
GET /api/v1/watches/{watch_id}
PATCH /api/v1/watches/{watch_id}
PATCH /api/v1/watches/{watch_id}/status
DELETE /api/v1/watches/{watch_id}
POST /api/v1/watches/{watch_id}/price-check
GET /api/v1/watches/{watch_id}/price-history
```

Saved URLs are not restricted to eBay. Automatic provider checks support eBay US only.

### Alerts and dashboard

```http
GET /api/v1/dashboard/summary
GET /api/v1/stores
GET /api/v1/alerts
PATCH /api/v1/alerts/read-all
PATCH /api/v1/alerts/{alert_id}
DELETE /api/v1/alerts/{alert_id}
```

### Notifications

```http
GET /api/v1/auth/me/notification-preferences
PATCH /api/v1/auth/me/notification-preferences
PUT /api/v1/auth/me/push-subscription
DELETE /api/v1/auth/me/push-subscription
```

### Administrator accounts

```http
GET /api/v1/admin/users
POST /api/v1/admin/users
PATCH /api/v1/admin/users/{user_id}
DELETE /api/v1/admin/users/{user_id}
```

These endpoints require an active administrator account.

## 7. Password reset

The password-reset request endpoint always returns a generic success response. When the account exists and SMTP is configured, it receives a one-time link that expires after 30 minutes.

Example confirmation request:

```json
{
  "token": "<reset-token>",
  "new_password": "<new-password>"
}
```

Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, and `SMTP_USE_TLS` before live testing.

## 8. eBay provider

Configure:

```dotenv
EBAY_CLIENT_ID=<client-id>
EBAY_CLIENT_SECRET=<client-secret>
EBAY_API_BASE_URL=https://api.ebay.com
EBAY_MARKETPLACE_ID=EBAY_US
EBAY_REQUEST_TIMEOUT_SECONDS=10
```

The provider may return authentication, unavailable, or unsupported-store failures. Live credentials and representative listings must be tested before relying on scheduled checks.

## 9. Scheduled price checks

Run a one-shot worker:

```powershell
Set-Location backend
python -m app.tasks.run_price_checks
```

The worker:

- Processes active watches.
- Records successful observations.
- Logs failures to `backend/logs/price-checks.log`.
- Retries failed watches on later runs.
- Exits with status `1` when any watch fails.
- Acquires a PostgreSQL session advisory lock before processing.
- Skips and logs an overlapping invocation when the lock is unavailable.

Deploy one external two-hour scheduler. Do not run duplicate scheduler entries or start the worker inside FastAPI lifespan handlers.

### Render Cron job

The repository includes a Render Blueprint in `render.yaml` for a two-hour price-check Cron job. Before deploying it:

1. Change the Blueprint's `region` to match the existing Render PostgreSQL database. The current value, `oregon`, is Render's default and may not match your database.
2. Create or update the Blueprint from this repository and review the Cron service plan and cost before applying it.
3. Set `DATABASE_URL` to the same private PostgreSQL connection string used by the API.
4. Set the eBay client ID, secret, and API base URL as a matching credential set. Use the Sandbox host and credentials only for Sandbox listings; switch to production credentials and `https://api.ebay.com` before live operation.
5. Add the API service's SMTP and VAPID environment variables to the Cron service if scheduled checks should deliver email or browser-push notifications.
6. Run the Cron job once from Render and inspect its logs and database observations before relying on its recurring schedule.

The Cron schedule is interpreted in UTC. Disable the local Windows task (`PriceAlerts-PriceCheck`) once the production schedule is active. The PostgreSQL advisory lock prevents simultaneous runs, but it does not prevent duplicate sequential schedules.

Example Windows Task Scheduler:

- Program: the virtual-environment Python executable
- Arguments: `-m app.tasks.run_price_checks`
- Start in: `backend`
- If already running: Do not start a new instance

The advisory lock provides cross-process protection even if scheduling configuration changes, but duplicate scheduler entries should still be avoided.

## 10. Notification setup

For browser push:

1. Generate VAPID public/private keys.
2. Set `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, and `VAPID_SUBJECT`.
3. Subscribe from Settings.
4. Verify delivery with a real browser and valid permissions.

Push subscriptions are stored per user. SMTP and browser push must be verified independently because neither is guaranteed by passing application tests.

## 11. Backend tests

Run the full backend suite:

```powershell
Set-Location backend
python -m pytest tests -q
```

Run one test module:

```powershell
python -m pytest tests/test_price_check_worker.py -q
```

Tests cover authentication, profiles, avatars, watches, price checks, dashboard, alerts, administrator access, and worker behavior.

## 12. Frontend tests

```powershell
Set-Location frontend
npm run test:run
npm run build
```

The build command verifies that Vite can compile the production frontend.

## 13. Optional load test

Install Locust:

```powershell
Set-Location backend
python -m pip install -r requirements-loadtest.txt
```

Run the included root-endpoint scenario:

```powershell
python -m locust -f locustfile.py --headless --users 500 --spawn-rate 50 --run-time 45s
```

This initial scenario validates basic API availability only. It does not exercise database-backed shopper routes. Run it only against an authorized local or test environment.

## 14. Troubleshooting

| Symptom | Check |
| --- | --- |
| `DATABASE_URL environment variable must be set` | Create `backend/.env` or set the process variable |
| Database connection failure | Verify PostgreSQL, database name, credentials, host, and network access |
| `JWT_SECRET_KEY environment variable must be set` | Set a non-empty secret and restart the API |
| CORS or browser request failure | Add the frontend origin to `FRONTEND_ORIGINS` |
| Frontend startup error for API URL | Copy `frontend/.env.example` and set `VITE_API_BASE_URL` |
| eBay `503` response | Verify eBay credentials and API configuration |
| Password-reset email missing | Verify SMTP settings and inspect application logs |
| Push notification missing | Verify VAPID keys and browser subscription |
| Worker skips every run | Check PostgreSQL advisory-lock ownership and another active worker |

## 15. Production checklist

- Use PostgreSQL.
- Apply migrations explicitly.
- Store secrets in a deployment secret manager.
- Configure CORS for production frontend origins.
- Schedule exactly one worker entry.
- Replace local avatar storage with durable shared storage.
- Enable HTTPS and secure browser push delivery.
- Configure application and worker log retention.
- Monitor provider, database, scheduler, email, and push failures.
- Verify backups and restore procedures.
