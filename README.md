# Price Alerts

**Automated price tracking and target-based alerts for online shoppers**

Price Alerts helps users save product pages, monitor prices, review historical observations, and receive an alert when a target price is reached.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Vue](https://img.shields.io/badge/Frontend-Vue%203-4FC08D?logo=vuedotjs&logoColor=white)](https://vuejs.org/)
[![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

---

## Overview

Price Alerts is a full-stack web application with a FastAPI backend, SQLAlchemy/PostgreSQL data layer, and Vue 3 frontend. The implementation is centered on an eBay US-focused MVP.

### Implemented capabilities

- Account registration, login, password reset, profile updates, and avatar uploads
- JWT authentication and administrator role enforcement
- Administrator account creation, updates, activation/deactivation, and deletion
- User-owned product watches with target prices and pause/resume controls
- Manual eBay US price checks and persisted price history
- Target-price in-app alerts with duplicate suppression
- Dashboard summaries, store summaries, alert management, and price-history views
- Email notification support and browser-push subscription support
- One-shot price-check worker with PostgreSQL session advisory-lock protection

### Current boundaries

- Automatic provider checks support eBay US listings only.
- Product URLs from unsupported stores may be saved, but they cannot be checked until a provider is added.
- The API does not start a scheduler. A deployment platform must schedule one worker process.
- Email and browser-push delivery require environment credentials and live verification.
- Avatar files are stored on the local backend filesystem and require durable object storage for a production multi-instance deployment.

## Product flow

The intended user journey is:

1. Register or sign in.
2. Add a product URL and desired target price.
3. Check the price manually or through the scheduled worker.
4. Review saved observations and dashboard/store summaries.
5. Read or dismiss an alert when the target condition is met.

## Technology

| Area | Technology |
| --- | --- |
| Frontend | Vue 3, Vite, Vue Router 5 |
| Backend API | Python, FastAPI |
| Data access | SQLAlchemy |
| Database | PostgreSQL |
| Authentication | `pwdlib` password hashing, JWT access tokens |
| Notifications | SMTP email, Web Push (VAPID) |
| Tests | Pytest, Vitest |

## Quick start

See the [Implementation Guide](./Implementation_Guide.md) for prerequisites, environment setup, migrations, local commands, and API examples.

Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env`. Configure all required secrets locally and never commit environment-specific values.

### Try the local demo account

After starting the local PostgreSQL database and applying the backend setup, seed a demo account with chart data:

```powershell
cd backend
python -m app.tasks.seed_demo_data
```

The seed command refuses database hosts other than `localhost`, `127.0.0.1`, or `::1`. It is for local development only and must not be used against a deployed database. It prompts for a display name, login email, and password twice; password input is hidden and must be at least eight characters. You can choose your own credentials. If the email already belongs to a local account, enter that account's password to seed its demo data without changing the password.

Sign in at `http://localhost:5173/register?mode=signin` using the email and password entered during seeding. No email is sent by the seed command.

The demo account includes three sample products, 30 days of price history for each, and one unread target-price alert. Open the Dashboard to try its 7-, 30-, and 90-day trends, or open Price History to switch products and date ranges. Sample product URLs use `example.com`; they do not represent live listings or support automatic price checks. Running the seed command again for the same account will not add duplicate sample watches.

For local testing, use this email when prompted by the seed command and choose a disposable password:

- Email: `user@example.com`

The seed command asks you to enter the password twice. Use it only with a local development database; do not commit passwords or use them for production accounts.

## Documentation

- [Product Requirements Document](./PRD.md) - Product scope, requirements, acceptance criteria, and release gaps
- [Implementation Guide](./Implementation_Guide.md) - Environment setup, operations, testing, and troubleshooting
- [Technical Architecture](./Technical_Architecture.md) - Components, data model, request flows, and deployment boundaries

## License

MIT License.

---

Built by Arafat J. | Python Backend Developer
