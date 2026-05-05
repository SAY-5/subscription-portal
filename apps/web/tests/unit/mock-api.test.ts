import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { mockApiCall, resetMockState } from "@/lib/mock-api";
import type { Order, PaymentMethod, Subscription } from "@/lib/types";

beforeEach(() => {
  resetMockState();
});

afterEach(() => {
  resetMockState();
});

describe("mock plan endpoint", () => {
  it("returns the demo subscription", async () => {
    const sub = await mockApiCall<Subscription>("/api/me/plan");
    expect(sub.plan.name).toBe("Standard");
    expect(sub.status).toBe("active");
  });
});

describe("mock orders skip", () => {
  it("marks an order skipped", async () => {
    const updated = await mockApiCall<Order>("/api/me/orders/102/skip", { method: "POST" });
    expect(updated.status).toBe("skipped");
  });

  it("rejects skipping an already-skipped order", async () => {
    await mockApiCall<Order>("/api/me/orders/102/skip", { method: "POST" });
    await expect(
      mockApiCall<Order>("/api/me/orders/102/skip", { method: "POST" }),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("rejects skipping a missing order", async () => {
    await expect(
      mockApiCall<Order>("/api/me/orders/9999/skip", { method: "POST" }),
    ).rejects.toMatchObject({ status: 404 });
  });
});

describe("mock orders reschedule", () => {
  it("rejects too-soon dates", async () => {
    await expect(
      mockApiCall<Order>("/api/me/orders/102/reschedule", {
        method: "POST",
        json: { scheduled_for: new Date(Date.now() + 60 * 1000).toISOString() },
      }),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("accepts a date 48h out", async () => {
    const target = new Date(Date.now() + 48 * 60 * 60 * 1000).toISOString();
    const updated = await mockApiCall<Order>("/api/me/orders/102/reschedule", {
      method: "POST",
      json: { scheduled_for: target },
    });
    expect(updated.scheduled_for).toBe(target);
  });
});

describe("mock payments", () => {
  it("returns existing methods", async () => {
    const list = await mockApiCall<PaymentMethod[]>("/api/me/payment-methods");
    expect(list.length).toBeGreaterThan(0);
    expect(list[0].is_default).toBe(true);
  });

  it("adds a new method", async () => {
    const added = await mockApiCall<PaymentMethod>("/api/me/payment-methods", {
      method: "POST",
      json: { provider_token: "tok_xyz" },
    });
    expect(added.id).toBeGreaterThan(0);
    expect(added.is_default).toBe(false);
  });

  it("rejects empty token", async () => {
    await expect(
      mockApiCall<PaymentMethod>("/api/me/payment-methods", {
        method: "POST",
        json: { provider_token: "" },
      }),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("setting default swaps default", async () => {
    const added = await mockApiCall<PaymentMethod>("/api/me/payment-methods", {
      method: "POST",
      json: { provider_token: "tok_b" },
    });
    await mockApiCall<PaymentMethod>(`/api/me/payment-methods/${added.id}/default`, {
      method: "POST",
    });
    const list = await mockApiCall<PaymentMethod[]>("/api/me/payment-methods");
    const def = list.find((m) => m.is_default);
    expect(def?.id).toBe(added.id);
  });

  it("delete promotes another to default", async () => {
    const added = await mockApiCall<PaymentMethod>("/api/me/payment-methods", {
      method: "POST",
      json: { provider_token: "tok_c" },
    });
    // The original method is default — delete it.
    const list = await mockApiCall<PaymentMethod[]>("/api/me/payment-methods");
    const original = list.find((m) => m.is_default && m.id !== added.id);
    expect(original).toBeDefined();
    await mockApiCall(`/api/me/payment-methods/${original!.id}`, { method: "DELETE" });
    const after = await mockApiCall<PaymentMethod[]>("/api/me/payment-methods");
    expect(after.find((m) => m.is_default)).toBeDefined();
  });
});
