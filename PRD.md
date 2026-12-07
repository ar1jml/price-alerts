# Price Alerts — Product Requirements Document

**Status:** Early development  
**Document scope:** Proposed product requirements; features marked planned are not implemented yet.

## 1. Product overview

Price Alerts is intended to help shoppers track the prices of products they are considering. A user adds a product, chooses a target price, and receives useful information when the price changes or reaches that target.

## 2. Problem and goals

Shoppers often revisit product pages to check prices and may miss a favorable price change. Price Alerts aims to:

- Reduce repetitive manual price checks.
- Help users compare current prices with their own target prices.
- Provide understandable price history for tracked products.
- Notify users when a configured price condition is met.

Price Alerts is an informational tool. It does not purchase products on a user's behalf or guarantee that a displayed price remains available.

## 3. Users

- **Price-conscious shopper:** wants to follow a product and buy when its price is acceptable.
- **Frequent online shopper:** wants a single place to review multiple tracked products.

## 4. Scope and implementation status

| Capability | Status |
| --- | --- |
| Register an account | Implemented in the backend |
| Log in and receive a JWT access token | Implemented in the backend |
| Request and complete password reset | Implemented |
| Connect the Vue registration and login UI to the backend | Implemented |
| Create, update, pause, resume, and delete user-owned product watches | Implemented |
| Save target prices and validate watch ownership | Implemented |
| Manually check an eBay US listing and persist observed prices | Implemented in the backend API |
| Show price history from the Products page | Implemented |
| Dedicated price-history charts and analytics | Implemented |
| Process active watches in a scheduled worker | Worker implemented; deployment scheduler configuration remains |
| Create and manage in-app alerts when a price reaches its target | Implemented |
| Send email or push notifications | Implemented; live delivery verification required |
| Show dashboard statistics, product trends, products, and recent alerts from user data | Implemented |
| Derive a user's monitored stores from product URLs | Implemented |
| Restrict user administration to administrators | Implemented; first administrator bootstrap required |

## 5. Functional requirements

### Accounts

- Registration accepts a first name, email, and password.
- Users can update their first name in account settings.
- Email addresses must be unique.
- Passwords must meet the API's minimum length requirement.
- Login verifies the supplied password against the stored password hash.
- Invalid login attempts return a generic authentication error.
- Successful login returns a signed, expiring access token.

### Product tracking

- A signed-in user can add and manage a product watch with a URL and target price. **Implemented.**
- Product watch data is private to the owning user. **Implemented.**
- A signed-in user can manually check an eBay US listing and review saved observations through the API. **Implemented.**
- Users may save product URLs from any store. Automatic price checks support eBay US; unsupported stores remain manual-only and return a validation error when checked.
- A one-shot scheduled worker is implemented; recurring scheduling is configured by deployment.
- Users can review saved price history and charts on the Price History page. **Implemented.**
- Dashboard aggregates are limited to the signed-in user's watches, observations, and alerts. **Implemented.**
- The Stores page lists normalized domains found in the signed-in user's watches and indicates provider support. **Implemented; read-only by design.**
- Administrators can create, update, deactivate, and delete accounts. **Implemented; admin role bootstrap and API authorization required.**

### Price history and notifications

- Manual price checks are recorded with their observation time. **Implemented in the backend.**
- Users can review recorded observations through the API and a Products page history dialog. **Implemented.**
- Dedicated price-history charts and analytics are implemented from saved observations.
- A one-shot worker processes active watches; one external scheduler runs it every two hours with overlap prevention. **Worker implemented; deployment configuration required.**
- An in-app alert is created when a checked price reaches or falls below the configured target. Duplicate alerts are suppressed until the price rises above the target. **Implemented.**
- Users can view, read, unread, and dismiss their own alerts. **Implemented.**
- Email and push delivery code is implemented; configured credentials, subscriptions, and live delivery still require verification.

## 6. Non-functional requirements

- Never store plaintext passwords.
- Keep secrets and database credentials out of tracked source files.
- Validate input at the API boundary and return appropriate HTTP status codes.
- Avoid exposing one user's products or alerts to another user.
- Make background price-check failures observable and retryable.
- Clearly indicate when price data was last checked; do not imply prices are guaranteed current.

## 7. Initial acceptance criteria

1. A user can register with a valid email and password.
2. Re-registering an existing email returns a conflict response.
3. Correct credentials return an access token; incorrect credentials return `401`.
4. A user can create a product watch with a URL and target price. **Implemented.**
5. A target-price condition can create a user in-app alert. **Implemented.**
6. Users cannot access another user's watches. **Implemented.**

## 8. Success measures

Once product tracking is implemented, evaluate:

- Number of active tracked products per user.
- Percentage of scheduled price checks completed successfully.
- Time between observing a target price and issuing its notification.
- User retention and notification usefulness.

Set numeric targets after collecting a baseline; no targets are assumed in this document.

## 9. Open product decisions

- Which stores and product URL formats are supported first?
- How frequently should products be checked, and what are the provider limits?
- Which notification channels are required for the first release?
- What should happen when a store blocks or changes its product page?
- Should users choose currency, locale, and notification quiet hours?
