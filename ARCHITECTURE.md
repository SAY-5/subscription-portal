# Architecture

## Data model

```
User (accounts)
 ├─ Subscription (plans)         status: active|paused|cancelled|past_due
 │   ├─ Plan (plans)             tier: basic|standard|premium
 │   ├─ DeliveryPreference (delivery)   one-to-one
 │   └─ Order[] (orders)         status: scheduled|skipped|shipped|cancelled
 └─ PaymentMethod[] (payments)   brand + last4 only, never the PAN
```

- `Plan` is shared catalog data. Tiers are seeded by `manage.py seed_demo`.
- `Subscription` is the join between a user and a plan with billing-period metadata. Only one active or past-due subscription is exposed via `/api/me/plan`.
- `DeliveryPreference` is one-to-one with `Subscription` and lazily created on first GET.
- `Order` rows are pre-seeded for the demo. A real implementation would have a periodic worker that emits the next order from each active subscription.
- `PaymentMethod` is scoped to the user, with a uniqueness constraint on `(user, provider_token)`.

All foreign keys to `User` cascade on delete. `Plan` is `PROTECT` so that an in-flight subscription cannot orphan a billing reference.

## Auth flow

1. The web app sends `email + password` to `POST /api/auth/token/` (simplejwt).
2. The handler returns `{access, refresh}`.
3. The Next.js app stores `access` in an httpOnly cookie (`sp_access`) and never exposes it to JS. Server components read it via `cookies()` and pass it to the API client.
4. Refresh is performed against `/api/auth/token/refresh/`. The refresh token is also held in an httpOnly cookie (out of scope for this project — the seed user's session is short-lived).

In the test E2E mode (`WEB_E2E_MOCK=1`) the cookie check is bypassed — the mock backend ignores auth entirely.

## Error envelope

Every error response uses a stable shape:

```json
{
  "code": "validation_error",
  "message": "scheduled_for must be at least 24 hours from now",
  "retryable": false,
  "request_id": "8e3f...",
  "fields": { "scheduled_for": ["..."] }
}
```

`code` values:

| code                  | http | retryable |
| --------------------- | ---- | --------- |
| `validation_error`    | 400  | no        |
| `authentication_failed` / `not_authenticated` | 401 | no |
| `permission_denied`   | 403  | no        |
| `not_found`           | 404  | no        |
| `method_not_allowed`  | 405  | no        |
| `conflict`            | 409  | yes       |
| `throttled`           | 429  | yes       |
| `internal_error`      | 500  | yes       |

`request_id` is a per-request UUID set by `RequestIDMiddleware`, propagated from `X-Request-ID` if the client supplies one.

## Order state machine

```
        scheduled ──skip()──▶ skipped (terminal for the customer)
            │
            ├─reschedule(scheduled_for)──▶ scheduled (date updated)
            │
            └─(worker, out of scope)──▶ shipped (terminal)
                                  └──▶ cancelled (terminal)
```

Validation rules (`apps/orders/serializers.py`):

- `scheduled_for` must be strictly in the future.
- `scheduled_for` must be ≥ 24 hours from now (operations buffer).
- `skip` and `reschedule` are rejected on terminal orders (`shipped|cancelled|skipped`).

The frontend uses the same Zod rule (`lib/schemas.ts:rescheduleSchema`) for fast-feedback client-side validation.

## Payment provider abstraction

`apps/payments/providers/__init__.py` defines a `PaymentProvider` Protocol with a single `tokenize(raw_token) -> PaymentMethodDetails` call. The default `FakePaymentProvider` (apps/payments/providers/fake.py) hashes the token to produce a deterministic brand + last4 — no I/O.

Swap path:

1. Implement a `StripePaymentProvider` (or any other) that wraps the Stripe SDK and returns `PaymentMethodDetails(provider_token, brand, last4)` from a real tokenisation response.
2. Set `PAYMENT_PROVIDER=apps.payments.providers.stripe.StripePaymentProvider` in settings.
3. The view layer never changes; brand + last4 storage is provider-agnostic.

The system never sees a raw PAN at any layer above the (third-party) tokenisation widget — keeping the PCI surface deliberately small.

## Pagination

Order lists use cursor pagination (DRF's `CursorPagination` keyed on `scheduled_for`). The cursor is opaque; clients only need to follow `next` and `previous`.

A separate URL-safe `(timestamp, id)` cursor codec (`apps/orders/cursor.py`) is exported for callers that need a transparent encoding — for example admin tools paging through DLQ entries or webhook deliveries.

## Webhooks

Subscription state changes fan out to tenant-configured HTTP endpoints.

```
order.{skipped,rescheduled,cancelled} ─▶ WebhookEvent.dispatch() ─▶ WebhookDelivery (pending)
                                                                        │
                                                          deliver_webhooks worker tick
                                                                        │
                                                  ┌───── 2xx → delivered
                                                  ├───── 4xx → failed (no retry; client error)
                                                  └───── 5xx / timeout / transport
                                                              │
                                                  attempt_count += 1
                                                  if attempt_count >= 5: status=dlq
                                                  else: scheduled_for += backoff[attempt-1]
```

| event             | trigger                                    |
| ----------------- | ------------------------------------------ |
| `order.skipped`   | post_save signal when status -> `skipped`  |
| `order.rescheduled` | view dispatches explicitly on success    |
| `order.cancelled` | post_save signal when status -> `cancelled` |

**Payload** is the canonical JSON encoding (sorted keys, no whitespace) of:

```json
{
  "order_id": <int>,
  "subscription_id": <int>,
  "status": "<order-status>",
  "scheduled_for": "<iso8601>",
  "total_cents": <int>
}
```

**Headers** sent with each delivery:

| header                  | value                                                      |
| ----------------------- | ---------------------------------------------------------- |
| `X-Webhook-Signature`   | `hex(hmac_sha256(endpoint.secret, raw_body_bytes))`        |
| `X-Webhook-Event`       | event type (e.g. `order.skipped`)                          |
| `X-Webhook-Delivery-Id` | the `WebhookDelivery.id` (idempotency key for receivers)   |

**Backoff:** `1, 2, 4, 8, 16` minutes after attempts 1..5. After the 5th attempt fails the row moves to `dlq`.

**DLQ** entries are inspectable + replayable via the admin API:

| method | path                                       | purpose                                  |
| ------ | ------------------------------------------ | ---------------------------------------- |
| GET    | `/api/admin/webhooks/dlq?cursor=`          | cursor-paginated list of DLQ deliveries  |
| POST   | `/api/admin/webhooks/dlq/{id}/replay`      | re-enqueue with `attempt_count = 0`      |

Both require `is_staff=True` and are tenant-scoped: a staff user only sees their own endpoints' DLQ.

## Deliberately not here

- A scheduler that creates orders for a billing period.
- A real payments processor integration.
- Email / push / SMS notifications on skip / reschedule.
- Multi-tenant (organization-level) admin views.
- Refunds, prorations, plan upgrades.
- Audit log persistence (errors carry a `request_id` but are not stored).
