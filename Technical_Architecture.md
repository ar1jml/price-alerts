# Price Alerts - Technical Architecture

## 1. System overview

Price Alerts is a full-stack application composed of a Vue 3 client and a FastAPI service. PostgreSQL provides persistent account, watch, observation, alert, notification, and push-subscription data.

```mermaid
flowchart LR
    Browser["Vue 3 / Vite<br/>Shopper and administrator UI"]
    Client["Swagger UI or API client"]
    API["FastAPI<br/>API version /api/v1"]
    Service["Authentication, watch,<br/>price, alert, and notification services"]
    Provider["eBay Browse API"]
    Worker["One-shot price-check worker"]
    Scheduler["External 2-hour scheduler"]
    DB[("PostgreSQL")]
    SMTP["SMTP provider"]
    Push["Browser Push service"]
    Files["Avatar file storage"]

    Browser --> API
    Client --> API
    API --> Service
    Service --> DB
    Service --> Provider
    Service --> SMTP
    Service --> Push
    API --> Files
    Scheduler --> Worker
    Worker --> Service
```

## 2. Backend structure

| Area | Responsibility |
| --- | --- |
| `app/main.py` | FastAPI application setup, middleware, lifespan, router registration, and static avatar serving |
| `app/api/` | HTTP routing and request/response mapping |
| `app/schemas/` | Pydantic request and response validation |
| `app/services/` | Authentication and domain business logic |
| `app/repositories/` | Product, observation, and alert database queries |
| `app/models/` | SQLAlchemy ORM entities |
| `app/db/` | Database engine and session factories |
| `app/core/` | Configuration and security helpers |
| `app/tasks/` | Administrative bootstrap and scheduled price-check execution |

The API does not start background jobs during application lifespan. Scheduled execution is delegated to an external process.

## 3. Frontend structure

The Vue application uses Vue Router for the public and dashboard areas. Major views include:

- Authentication: login, registration, and password reset
- Dashboard: summary cards and recent activity
- Products: watch CRUD and manual checks
- Price History: saved observations
- Stores: normalized domains derived from saved URLs
- Alerts: read, unread, and dismiss actions
- Settings: profile, avatar, notification preferences, and push subscription
- Users: administrator account management

API configuration is supplied through `VITE_API_BASE_URL`. The frontend requires this value to be present at startup.

## 4. Authentication flow

1. Registration validates input, checks email uniqueness, hashes the password, and persists the user.
2. Login verifies the account and password, then returns a signed JWT access token.
3. Protected endpoints resolve the bearer token to the current database user.
4. Administrator endpoints additionally require an active account with the `admin` role.
5. Password reset requests produce a generic response and only send a reset link when the account exists and SMTP is configured.

JWTs use `JWT_SECRET_KEY`, expire after `ACCESS_TOKEN_EXPIRE_MINUTES`, and identify the user with the token subject.

## 5. Price-check flow

1. An authenticated API request or the worker selects a product watch.
2. Store support validation determines whether a provider can retrieve a price.
3. The eBay provider retrieves a US marketplace listing.
4. Successful results are saved as price observations.
5. The target comparison creates or suppresses in-app alerts.
6. The worker records failures and exits non-zero when failures occur.
7. The worker acquires a PostgreSQL advisory lock before processing; overlapping invocations are skipped.

The worker uses one session-level lock throughout the run and releases it after processing. Non-PostgreSQL databases are rejected for overlap-protected worker execution.

## 6. Data model

### User

- Unique email
- First name and avatar URL
- Password hash
- Role: `user` or `admin`
- Active status
- Notification preferences

### Product watch

- Owning user
- Product name and URL
- Target price and currency
- Provider or store metadata
- Active/paused status
- Target-reached state used for duplicate alert suppression

### Price observation

- Owning watch
- Observed price and currency
- Source/store information
- Observation time

### Price alert

- Owning user
- Product and watch snapshot
- Observed price and target price
- Currency and source
- Read/dismissed state
- Observation time

### Password reset token

- Owning user
- One-time token digest
- Expiration and usage state

### Push subscription

- Owning user
- Browser endpoint
- Public key and authentication secret

## 7. Configuration and secrets

Configuration is read from `backend/.env` or process environment variables. The `.env` file must not be committed.

Required core settings include:

- `DATABASE_URL`
- `JWT_SECRET_KEY`
- `FRONTEND_ORIGINS`

Optional or feature-specific settings include eBay credentials, SMTP credentials, VAPID keys, `ADMIN_EMAIL`, and `FRONTEND_URL`.

## 8. Deployment boundaries

- PostgreSQL should be used for production and for advisory locking.
- Database migrations must be applied explicitly before each deployment.
- Exactly one recurring scheduler entry should invoke the worker.
- SMTP credentials and sender configuration must be verified.
- VAPID keys must be generated and shared consistently with the frontend/backend deployment.
- Avatar storage must persist across deployments and be shared by every backend instance.
- Provider responses, worker failures, notification delivery, database health, and application health should be monitored.
- Backups and rollback procedures should be established before production use.

## 9. Remaining architectural work

- Add providers for stores beyond eBay US.
- Replace local avatar storage with durable object storage for a multi-instance deployment.
- Add centralized metrics, tracing, and alert routing.
- Add a durable scheduled-job history separate from application logs.
- Document and automate migrations and deployment release steps.
