import { describe, expect, it } from "vitest";
import { addressSchema, deliveryPrefSchema, rescheduleSchema } from "@/lib/schemas";

describe("addressSchema", () => {
  it("accepts a valid address", () => {
    const r = addressSchema.safeParse({
      line1: "1 Main",
      city: "Austin",
      region: "TX",
      postal_code: "78701",
      country: "US",
    });
    expect(r.success).toBe(true);
  });

  it("rejects missing required fields", () => {
    const r = addressSchema.safeParse({});
    expect(r.success).toBe(false);
  });

  it("rejects 3-letter country", () => {
    const r = addressSchema.safeParse({
      line1: "1 Main",
      city: "Austin",
      region: "TX",
      postal_code: "78701",
      country: "USA",
    });
    expect(r.success).toBe(false);
  });
});

describe("deliveryPrefSchema", () => {
  it("rejects out-of-range dow", () => {
    const r = deliveryPrefSchema.safeParse({
      frequency: "weekly",
      preferred_dow: 7,
      address: {
        line1: "1 Main",
        city: "Austin",
        region: "TX",
        postal_code: "78701",
        country: "US",
      },
    });
    expect(r.success).toBe(false);
  });

  it("rejects invalid frequency", () => {
    const r = deliveryPrefSchema.safeParse({
      frequency: "yearly",
      preferred_dow: 0,
      address: {
        line1: "1 Main",
        city: "Austin",
        region: "TX",
        postal_code: "78701",
        country: "US",
      },
    });
    expect(r.success).toBe(false);
  });
});

describe("rescheduleSchema", () => {
  it("rejects past dates", () => {
    const r = rescheduleSchema.safeParse({
      scheduled_for: new Date(Date.now() - 86_400_000).toISOString(),
    });
    expect(r.success).toBe(false);
  });

  it("rejects too soon", () => {
    const r = rescheduleSchema.safeParse({
      scheduled_for: new Date(Date.now() + 60 * 60 * 1000).toISOString(),
    });
    expect(r.success).toBe(false);
  });

  it("accepts a date 48h out", () => {
    const r = rescheduleSchema.safeParse({
      scheduled_for: new Date(Date.now() + 48 * 60 * 60 * 1000).toISOString(),
    });
    expect(r.success).toBe(true);
  });
});
