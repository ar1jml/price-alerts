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

## Remaining before production launch

The core MVP is implemented. Complete and verify these deployment and operational tasks before a public launch:

- [ ] Configure exactly one recurring price-check worker and verify it with representative live eBay US listings.
- [ ] Configure SMTP and VAPID credentials, then test password-reset email and browser-push delivery end to end.
- [ ] Apply database migrations and verify that backups can be restored.
- [ ] Move avatar files to durable shared storage before running multiple backend instances.
- [ ] Set up monitoring and log retention for application, database, provider, worker, and notification failures.
- [ ] Complete production security and shopper acceptance checks, including mobile use, account deletion, secret rotation, and incident procedures.

The current MVP supports automatic checks for eBay US only. Additional stores, currency or locale preferences, quiet hours, and shared watch lists are future product scope, not launch requirements for this MVP.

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

### Seed and sign in to the local demo account

After starting the local PostgreSQL database and applying the backend setup, seed a demo account with chart data:

```powershell
cd backend
python -m app.tasks.seed_demo_data
```

The seed command refuses database hosts other than `localhost`, `127.0.0.1`, or `::1`. It is for local development only and must not be used against a deployed database. When prompted, enter a display name, a new email address (or an existing account's email and current password), and a password twice. Password input is hidden and must be at least eight characters. The seed command does not reset an existing account's password.

Once the backend and frontend are running, open `http://localhost:5173/register?mode=signin` and sign in with the same email and password you entered during seeding. No email is sent by the seed command. If the email is already registered and you do not know its password, choose a different email for the demo account.

The demo account includes two sample products, 30 days of price history for each, and one unread target-price alert. Open the Dashboard to try its 7-, 30-, and 90-day trends, or open Price History to switch products and date ranges. Sample product URLs use `example.com`; they do not represent live listings or support automatic price checks. Running the seed command again for the same account removes the retired fitness-watch sample and does not add duplicate sample watches.

## Documentation

- [Product Requirements Document](./PRD.md) - Product scope, requirements, acceptance criteria, and release gaps
- [Implementation Guide](./Implementation_Guide.md) - Environment setup, operations, testing, and troubleshooting
- [Technical Architecture](./Technical_Architecture.md) - Components, data model, request flows, and deployment boundaries

## License

MIT License

Copyright (c) 2026 Massachusetts Institute of Technology.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

Built by Arafat J. | Python Backend Developer
