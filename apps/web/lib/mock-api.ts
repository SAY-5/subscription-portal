// In-process mock API. Used when WEB_E2E_MOCK=1 so Playwright tests can
// exercise the full UI surface without booting Django + Postgres.
//
// The mock state is module-scoped and is intentionally kept simple: it
// emulates just enough of the backend semantics to drive the four account
// pages.
import type {
  DeliveryPreference,
  Order,
  OrderListResponse,
  PaymentMethod,
  Subscription,
} from "./types";

interface MockState {
  subscription: Subscription;
  delivery: DeliveryPreference;
  orders: Order[];
  payments: PaymentMethod[];
  nextPaymentId: number;
}

function freshState(): MockState {
  const now = Date.now();
  const day = 24 * 60 * 60 * 1000;
  return {
    subscription: {
      id: 1,
      plan: {
        id: 2,
        name: "Standard",
        tier: "standard",
        price_cents: 1999,
        price: "19.99",
        billing_cycle: "monthly",
        features: ["2 deliveries / month", "Priority support", "Skip up to 2 orders / quarter"],
      },
      status: "active",
      started_at: new Date(now - 30 * day).toISOString(),
      current_period_end: new Date(now + 15 * day).toISOString(),
      cancel_at_period_end: false,
    },
    delivery: {
      frequency: "monthly",
      preferred_dow: 2,
      address: {
        line1: "742 Evergreen Terrace",
        line2: "",
        city: "Springfield",
        region: "IL",
        postal_code: "62704",
        country: "US",
      },
      updated_at: new Date(now).toISOString(),
    },
    orders: [
      {
        id: 101,
        status: "shipped",
        scheduled_for: new Date(now - 10 * day).toISOString(),
        total_cents: 1999,
      },
      {
        id: 102,
        status: "scheduled",
        scheduled_for: new Date(now + 7 * day).toISOString(),
        total_cents: 1999,
      },
      {
        id: 103,
        status: "scheduled",
        scheduled_for: new Date(now + 37 * day).toISOString(),
        total_cents: 1999,
      },
    ],
    payments: [
      {
        id: 201,
        provider: "fake",
        brand: "visa",
        last4: "4242",
        is_default: true,
        created_at: new Date(now - 60 * day).toISOString(),
      },
    ],
    nextPaymentId: 202,
  };
}

let state: MockState = freshState();

export function isMockEnabled(): boolean {
  return (
    process.env.WEB_E2E_MOCK === "1" || process.env.NEXT_PUBLIC_WEB_E2E_MOCK === "1"
  );
}

export function resetMockState(): void {
  state = freshState();
}

export function getMockState(): MockState {
  return state;
}

interface CallInit {
  method?: string;
  json?: unknown;
}

function notFound() {
  return Promise.reject({
    status: 404,
    body: { code: "not_found", message: "Not found", retryable: false, request_id: "mock" },
  });
}

function badRequest(msg: string) {
  return Promise.reject({
    status: 400,
    body: { code: "validation_error", message: msg, retryable: false, request_id: "mock" },
  });
}

export async function mockApiCall<T>(path: string, init: CallInit = {}): Promise<T> {
  const method = (init.method || "GET").toUpperCase();
  // Plan
  if (path === "/api/me/plan" && method === "GET") {
    return state.subscription as unknown as T;
  }
  // Delivery
  if (path === "/api/me/delivery" && method === "GET") {
    return state.delivery as unknown as T;
  }
  if (path === "/api/me/delivery" && method === "PATCH") {
    const data = (init.json ?? {}) as Partial<DeliveryPreference>;
    if (data.frequency && !["weekly", "biweekly", "monthly"].includes(data.frequency as string)) {
      return badRequest("invalid frequency");
    }
    state.delivery = { ...state.delivery, ...data, updated_at: new Date().toISOString() };
    return state.delivery as unknown as T;
  }
  // Orders
  if (path.startsWith("/api/me/orders") && method === "GET") {
    const resp: OrderListResponse = {
      next: null,
      previous: null,
      results: [...state.orders].sort(
        (a, b) => Date.parse(a.scheduled_for) - Date.parse(b.scheduled_for),
      ),
    };
    return resp as unknown as T;
  }
  const skipMatch = path.match(/^\/api\/me\/orders\/(\d+)\/skip$/);
  if (skipMatch && method === "POST") {
    const id = Number(skipMatch[1]);
    const order = state.orders.find((o) => o.id === id);
    if (!order) return notFound();
    if (order.status !== "scheduled") return badRequest(`cannot skip in ${order.status}`);
    order.status = "skipped";
    return order as unknown as T;
  }
  const reschedMatch = path.match(/^\/api\/me\/orders\/(\d+)\/reschedule$/);
  if (reschedMatch && method === "POST") {
    const id = Number(reschedMatch[1]);
    const order = state.orders.find((o) => o.id === id);
    if (!order) return notFound();
    if (order.status !== "scheduled") return badRequest(`cannot reschedule in ${order.status}`);
    const data = (init.json ?? {}) as { scheduled_for?: string };
    if (!data.scheduled_for) return badRequest("scheduled_for required");
    const target = Date.parse(data.scheduled_for);
    if (Number.isNaN(target)) return badRequest("invalid date");
    if (target < Date.now() + 24 * 60 * 60 * 1000) {
      return badRequest("must be at least 24 hours out");
    }
    order.scheduled_for = new Date(target).toISOString();
    return order as unknown as T;
  }
  // Payments
  if (path === "/api/me/payment-methods" && method === "GET") {
    return state.payments as unknown as T;
  }
  if (path === "/api/me/payment-methods" && method === "POST") {
    const data = (init.json ?? {}) as { provider_token?: string };
    if (!data.provider_token) return badRequest("provider_token required");
    const id = state.nextPaymentId++;
    const pm: PaymentMethod = {
      id,
      provider: "fake",
      brand: "mastercard",
      last4: String(id).padStart(4, "0").slice(-4),
      is_default: state.payments.length === 0,
      created_at: new Date().toISOString(),
    };
    state.payments = [...state.payments, pm];
    return pm as unknown as T;
  }
  const defaultMatch = path.match(/^\/api\/me\/payment-methods\/(\d+)\/default$/);
  if (defaultMatch && method === "POST") {
    const id = Number(defaultMatch[1]);
    const pm = state.payments.find((p) => p.id === id);
    if (!pm) return notFound();
    state.payments = state.payments.map((p) => ({ ...p, is_default: p.id === id }));
    return state.payments.find((p) => p.id === id) as unknown as T;
  }
  const deleteMatch = path.match(/^\/api\/me\/payment-methods\/(\d+)$/);
  if (deleteMatch && method === "DELETE") {
    const id = Number(deleteMatch[1]);
    const pm = state.payments.find((p) => p.id === id);
    if (!pm) return notFound();
    const wasDefault = pm.is_default;
    state.payments = state.payments.filter((p) => p.id !== id);
    if (wasDefault && state.payments.length > 0) {
      state.payments[0].is_default = true;
    }
    return undefined as unknown as T;
  }
  return notFound();
}
