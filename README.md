# subscription-portal

A self-service subscription management portal where customers view their plan, update delivery preferences, skip or reschedule upcoming orders, and manage payment methods. The payment processor is mocked behind a small interface so the project is self-contained — no real keys, no network calls.

## Tech

| Layer    | Stack                                              |
| -------- | -------------------------------------------------- |
| Frontend | Next.js 14 (App Router), TypeScript, Tailwind CSS  |
| Backend  | Django 5, Django REST Framework, simplejwt         |
| Database | PostgreSQL 16                                      |
| Auth     | JWT (httpOnly cookie on the web app)               |
| Tests    | pytest + factory_boy on the API; Vitest + Playwright on the web |
| Lint     | ruff (api), eslint + prettier (web)                |
| Types    | mypy (api), tsc strict (web)                       |

## Layout

```
apps/
  api/   Django project (config + apps/{accounts,plans,delivery,orders,payments})
  web/   Next.js app (app/account/{plan,delivery,orders,payment})
.github/workflows/ci.yml     lint, type, test, e2e, build
docker-compose.yml           postgres + api + web for local dev
docs/screenshots/            placeholder — see "Screenshots" below
```

## Quickstart (Docker)

```sh
docker compose up --build
# api on :8000, web on :3000
# the api container runs migrate + seed_demo on start
```

Demo credentials seeded: `demo@example.com` / `demo-password-123`.

## Quickstart (local)

```sh
# API
cd apps/api
poetry install
cp .env.example .env  # adjust DATABASE_URL if needed
poetry run python manage.py migrate
poetry run python manage.py seed_demo
poetry run python manage.py runserver

# Web (separate shell)
cd apps/web
pnpm install
cp .env.example .env.local
pnpm dev
```

Open <http://localhost:3000>.

## Tests

```sh
make test           # api + web unit
make e2e            # Playwright (uses an in-process mock backend)
```

Per-stack:

```sh
cd apps/api && poetry run pytest                 # 41 tests, ~96% line coverage
cd apps/web && pnpm test:run                     # 36 unit tests
cd apps/web && WEB_E2E_MOCK=1 NEXT_PUBLIC_WEB_E2E_MOCK=1 pnpm exec playwright test
```

The Playwright suite uses a Next.js route at `/api/mock/*` backed by an in-process state store, so it never touches Django or Postgres. This keeps CI fully hermetic and the suite under 10 seconds on a single browser.

## Mobile responsiveness

Layouts were audited at three widths:

| Width | Device class          | Notes                                                    |
| ----- | --------------------- | -------------------------------------------------------- |
| 375px | iPhone SE / small     | Single column, 44px+ touch targets, no horizontal scroll |
| 768px | iPad / tablet         | Two-column form grids; nav stays inline                  |
| 1280px| desktop               | Two-column dashboard cards, max content width 4xl        |

The Playwright suite includes a `mobile-chrome` project (Pixel 5 viewport) that runs the same scenarios against the mobile layout.

## What this is not

- Not a real payment processor integration. `PaymentProvider` is an interface; the default `FakePaymentProvider` returns deterministic tokens. To wire Stripe, implement `tokenize()` against the Stripe SDK and set `PAYMENT_PROVIDER` in settings.
- Not a recurring-billing engine. There is no scheduler that creates orders or charges cards — orders are seeded for the demo.
- Not an email / notification system. Skip / reschedule changes mutate state but do not notify the customer.
- Not multi-tenant. Single-customer scope per JWT.

## Screenshots

Run the project locally and capture the four account pages into `docs/screenshots/`:

- `plan.png` — `/account/plan`
- `delivery.png` — `/account/delivery`
- `orders.png` — `/account/orders`
- `payment.png` — `/account/payment`

Real screenshots are not committed because the CI does not boot a browser session against seeded data.

## Documentation

- [`ARCHITECTURE.md`](./ARCHITECTURE.md) — data model, auth flow, order state machine, provider abstraction.
- [`apps/api/README.md`](./apps/api/README.md) — backend setup details.
- OpenAPI schema served at `/api/schema/`; Swagger UI at `/api/docs/` when the backend is running.

## License

MIT — see [`LICENSE`](./LICENSE).
