// Typed fetch wrapper around the Django REST API.
// In E2E mode (WEB_E2E_MOCK=1) all requests are routed to in-process mock
// handlers so the suite is fully hermetic and never touches the real backend.
import type {
  ApiError,
  DeliveryPreference,
  Order,
  OrderListResponse,
  PaymentMethod,
  Subscription,
} from "./types";
import { mockApiCall, isMockEnabled } from "./mock-api";

const SERVER_API_BASE_URL = process.env.API_BASE_URL || "http://localhost:8000";
const CLIENT_API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

function getBaseUrl(): string {
  return typeof window === "undefined" ? SERVER_API_BASE_URL : CLIENT_API_BASE_URL;
}

export class ApiClientError extends Error {
  status: number;
  body: ApiError;

  constructor(status: number, body: ApiError) {
    super(body.message || `Request failed with ${status}`);
    this.status = status;
    this.body = body;
  }
}

interface RequestInitWithToken extends RequestInit {
  token?: string;
  json?: unknown;
}

async function request<T>(path: string, init: RequestInitWithToken = {}): Promise<T> {
  const { token, json, headers, ...rest } = init;
  if (isMockEnabled()) {
    if (typeof window === "undefined") {
      // Server-side: call the mock directly so server components avoid the round trip.
      return mockApiCall<T>(path, { ...rest, json });
    }
    // Client-side: route through the internal proxy so we share state with SSR.
    const proxied = path.replace("/api/me/", "/api/mock/");
    const finalHeaders: Record<string, string> = {
      Accept: "application/json",
      ...(headers as Record<string, string> | undefined),
    };
    let body = init.body;
    if (json !== undefined) {
      finalHeaders["Content-Type"] = "application/json";
      body = JSON.stringify(json);
    }
    const res = await fetch(proxied, {
      ...rest,
      headers: finalHeaders,
      body,
      cache: "no-store",
    });
    if (!res.ok) {
      let errBody: ApiError;
      try {
        errBody = (await res.json()) as ApiError;
      } catch {
        errBody = {
          code: "internal_error",
          message: res.statusText,
          retryable: res.status >= 500,
          request_id: "",
        };
      }
      throw new ApiClientError(res.status, errBody);
    }
    if (res.status === 204) return undefined as T;
    return (await res.json()) as T;
  }
  const finalHeaders: Record<string, string> = {
    Accept: "application/json",
    ...(headers as Record<string, string> | undefined),
  };
  let body = init.body;
  if (json !== undefined) {
    finalHeaders["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  }
  if (token) {
    finalHeaders["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(`${getBaseUrl()}${path}`, {
    ...rest,
    headers: finalHeaders,
    body,
    cache: "no-store",
  });
  if (!res.ok) {
    let body: ApiError;
    try {
      body = (await res.json()) as ApiError;
    } catch {
      body = {
        code: "internal_error",
        message: res.statusText,
        retryable: res.status >= 500,
        request_id: "",
      };
    }
    throw new ApiClientError(res.status, body);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

export const api = {
  getPlan: (token?: string) => request<Subscription>("/api/me/plan", { token }),
  getDelivery: (token?: string) => request<DeliveryPreference>("/api/me/delivery", { token }),
  updateDelivery: (data: unknown, token?: string) =>
    request<DeliveryPreference>("/api/me/delivery", {
      method: "PATCH",
      json: data,
      token,
    }),
  listOrders: (token?: string, cursor?: string) =>
    request<OrderListResponse>(
      `/api/me/orders${cursor ? `?cursor=${encodeURIComponent(cursor)}` : ""}`,
      { token },
    ),
  skipOrder: (id: number, token?: string) =>
    request<Order>(`/api/me/orders/${id}/skip`, { method: "POST", token }),
  rescheduleOrder: (id: number, scheduled_for: string, token?: string) =>
    request<Order>(`/api/me/orders/${id}/reschedule`, {
      method: "POST",
      json: { scheduled_for },
      token,
    }),
  listPayments: (token?: string) =>
    request<PaymentMethod[]>("/api/me/payment-methods", { token }),
  addPayment: (provider_token: string, token?: string) =>
    request<PaymentMethod>("/api/me/payment-methods", {
      method: "POST",
      json: { provider_token },
      token,
    }),
  setDefaultPayment: (id: number, token?: string) =>
    request<PaymentMethod>(`/api/me/payment-methods/${id}/default`, {
      method: "POST",
      token,
    }),
  removePayment: (id: number, token?: string) =>
    request<void>(`/api/me/payment-methods/${id}`, { method: "DELETE", token }),
};
