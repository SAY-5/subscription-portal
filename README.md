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

The Playwright suite includes a `mobile-chrome` project (Pixel 5 viewport) that runs the same scenarios against the mobile layout, plus a dedicated `mobile.spec.ts` that asserts on a 375px viewport: no horizontal scroll, every interactive control >= 44px on its largest axis, all four account pages mount cleanly.

## Load bench

A hand-rolled async httpx harness lives at `bench/load.py`.

```sh
# Local: 100 users x 5 minutes against a Django dev server.
make bench

# CI smoke: 10 users x 30s.
make bench-smoke

# Drift gate vs the checked-in baseline (>30% regression fails).
make bench-regress
```

Each run writes `bench/results/<timestamp>.json` plus a terse columnar text report. Indicative numbers from `make bench-smoke` against `runserver` + sqlite on a 2024 M3 Mac:

| metric          | list_orders | skip_order | reschedule_order | overall |
| --------------- | ----------- | ---------- | ---------------- | ------- |
| throughput rps  |             |            |                  | ~290    |
| p50 latency ms  | 39          | 24         | 24               | 34      |
| p95 latency ms  | 51          | 35         | 34               | 49      |
| p99 latency ms  | 62          | 58         | 48               | 60      |
| error rate      | 0           | 0          | 0                | 0       |

CI numbers will be lower (2-vCPU shared runner). `bench/baseline.json` is the gate the regression check compares against; rotate it deliberately when an intentional perf shift is accepted.

## Webhooks

State changes (`order.skipped`, `order.rescheduled`, `order.cancelled`) fan out to tenant-configured HTTP endpoints with HMAC-SHA256 signed payloads. The delivery worker runs via `python manage.py deliver_webhooks` (one-shot) or `--loop` (long-running). Failed deliveries retry on the schedule `1, 2, 4, 8, 16` minutes and then move to a dead-letter queue. See [ARCHITECTURE.md#webhooks](./ARCHITECTURE.md#webhooks) for the full contract — payload shape, headers, retry policy, and the admin DLQ API.

## Receipts

Each order has a downloadable PDF receipt. The flow is two-step so the PDF can be served without leaking the JWT:

```
GET /api/me/orders/{id}/receipt.pdf            # auth: JWT
  -> { "url": "<signed link>", "expires_at": <ts> }
GET <signed link>                              # auth: signature only
  -> 200 application/pdf
```

The signed URL is HMAC-SHA256 over `(order_id, expires_at)`, valid for one hour, and unsigned/tampered links return 403. Receipt bytes are deterministic — `SOURCE_DATE_EPOCH` is pinned and the canvas is created with `invariant=1`, so the same order produces a byte-identical PDF on every render. The streaming endpoint includes the `X-Receipt-SHA256` header for downstream caching.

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
