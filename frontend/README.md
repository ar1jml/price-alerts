# Price Alerts Frontend

The frontend is a Vue 3 single-page application built with Vite. It provides account authentication, product watch management, dashboard summaries, store information, price history, alerts, settings, and administrator account management.

## Prerequisites

- Node.js and npm
- The FastAPI backend running locally or reachable over HTTPS

## Configuration

Copy `.env.example` to `.env` and set:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
```

`VITE_API_BASE_URL` is required at application startup.

## Development

```powershell
npm install
npm run dev
```

The Vite development server reports its local URL, normally `http://127.0.0.1:5173`.

## Validation

```powershell
npm run test:run
npm run build
```

## Application routes

| Route | Purpose |
| --- | --- |
| `/login` | Sign in |
| `/register` | Create an account |
| `/reset-password` | Complete a password reset |
| `/dashboard` | Dashboard summary |
| `/dashboard/products` | Product watch management |
| `/price-history` | Recorded price observations |
| `/dashboard/stores` | Monitored store domains |
| `/dashboard/alerts` | Alert inbox |
| `/dashboard/settings` | Profile, notification, push, and avatar settings |
| `/dashboard/users` | Administrator account management |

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
