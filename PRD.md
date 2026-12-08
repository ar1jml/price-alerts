# Price Alerts - Product Requirements Document

**Status:** Active MVP implementation
**Primary provider:** eBay US
**Document scope:** Product scope, implemented behavior, and release-readiness gaps

## 1. Product overview

Price Alerts helps shoppers monitor products and decide when an item reaches a target price. A user saves a product URL and target price, records successful provider checks, reviews price history, and receives an in-app alert when the target condition is met.

The application is informational. It does not purchase products or guarantee that a displayed price remains available.

## 2. Problem and goals

Shoppers commonly revisit product pages and risk missing favorable price changes. The product aims to:

- Reduce repetitive manual price checks.
- Store target prices chosen by each user.
- Preserve a useful history of observed prices.
- Identify when a product reaches or falls below a target.
- Surface alerts and dashboard information in a single interface.

## 3. Target users

- **Price-conscious shopper:** wants to track an item and wait for an acceptable price.
- **Frequent online shopper:** wants to organize several product targets.
- **Administrator:** manages user accounts and operational access.

## 4. Scope and implementation status

| Capability | Status |
| --- | --- |
| Register and log in | Implemented |
| Reset a password by email | Implemented |
| Update profile details and avatar | Implemented |
| Create, update, pause, resume, and delete product watches | Implemented |
| Manually check an eBay US listing | Implemented |
| Save observations and display price history | Implemented |
| Create and manage target-price alerts | Implemented |
| Show dashboard and store summaries | Implemented |
| Protect account and watch data by ownership | Implemented |
| Restrict administrator operations | Implemented |
| Run a one-shot price-check worker | Implemented |
| Prevent overlapping worker runs on PostgreSQL | Implemented |
| Configure a production schedule | Deployment work |
| Verify eBay retrieval in production | Operational validation |
| Verify SMTP and browser-push delivery | Operational validation |

## 5. Functional requirements

### Account management

- Registration requires a first name, unique email address, and a valid password.
- Login returns a signed, expiring access token for valid credentials.
- Password reset requests do not reveal whether an email is registered.
- Reset links are one-time credentials and expire after 30 minutes.
- Authenticated users may update profile information and upload a JPEG, PNG, or WebP avatar up to 5 MB.
- Administrator operations require an active account with the `admin` role.

### Product watches

- A signed-in user may create a watch with a product URL and target price.
- Watch data is private to its owner.
- Users may save URLs from any store.
- Automatic price checks support eBay US listings only.
- Users may pause and resume watches.
- Deleting a watch removes its owned watch data; retained alerts remain usable snapshots.

### Price checks and history

- A successful manual or scheduled check records price, currency, source, and observation time.
- Provider and network failures are reported without being stored as successful observations.
- Users may review observations from the Products and Price History views.
- The worker processes active watches and retries failed watches on later runs.
- On PostgreSQL, the worker uses a session advisory lock to prevent duplicate overlapping processes.

### Alerts

- An in-app alert is created when an observed price reaches or falls below the target.
- Duplicate alerts are suppressed while the watch remains at or below target.
- A subsequent check above target resets the duplicate-suppression state.
- Users may list, read, unread, and dismiss their own alerts.

### Notifications

- Notification preferences are stored per account.
- Email delivery requires SMTP configuration.
- Browser-push delivery requires VAPID keys and a valid push subscription.
- Unconfigured notification channels must fail safely and remain observable.

## 6. Non-functional requirements

- Passwords must never be stored in plaintext.
- Secrets and database credentials must remain outside source control.
- API input must be validated and mapped to appropriate HTTP status codes.
- One user's watches, observations, and alerts must not be accessible to another user.
- Production failures must be observable through logs or monitoring.
- Price values must include source and observation context.
- Deployment must support database migration and backup procedures.

## 7. Acceptance criteria

1. A user can register and receive a newly created account.
2. Existing email addresses cannot be registered twice.
3. Valid credentials return a JWT; invalid credentials return `401`.
4. A user can create, view, update, pause, resume, and delete an owned watch.
5. One user cannot read or modify another user's watch.
6. A successful eBay check creates a persisted observation.
7. Reaching a target creates at most one active in-app alert until the price rises above target.
8. An administrator can manage accounts only with valid administrator authorization.
9. An overlapping worker invocation skips execution while another PostgreSQL worker holds the advisory lock.

## 8. Release checklist

Before a public launch, verify:

1. One production scheduler invokes the worker at the agreed cadence.
2. The PostgreSQL database and migration process are backed up and recoverable.
3. Representative eBay listings return reliable observations and expected failures are handled.
4. SMTP credentials and reset emails work end to end.
5. VAPID keys, push subscriptions, and browser delivery work end to end.
6. Profile and avatar storage are persistent and protected in the deployed environment.
7. Logging and monitoring expose worker, provider, notification, and database failures.
8. Shopper acceptance testing includes mobile registration, watch creation, history, and alerts.
9. Privacy, account deletion, secret rotation, and incident procedures are documented.

## 9. Open product decisions

- Which additional stores should receive provider support?
- What check cadence balances freshness, cost, and provider limits?
- Which notification channels are required for the MVP?
- What should the UI show when a provider blocks or changes a listing?
- Should future releases add currency selection, locale preferences, quiet hours, or shared watch lists?

## 10. Success measures

Measure outcomes after a controlled release:

- Active watches per user
- Scheduled-check success rate
- Time from target observation to in-app alert
- Notification delivery success
- User retention and alert usefulness

No numeric targets are assumed until real baseline data is available.
