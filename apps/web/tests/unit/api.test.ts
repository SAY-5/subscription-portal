import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const ORIGINAL_FETCH = global.fetch;

beforeEach(() => {
  delete (process.env as Record<string, string | undefined>).WEB_E2E_MOCK;
  vi.resetModules();
});

afterEach(() => {
  global.fetch = ORIGINAL_FETCH;
  vi.restoreAllMocks();
});

describe("ApiClientError", () => {
  it("wraps non-ok responses with the error body", async () => {
    global.fetch = vi.fn(async () =>
      new Response(
        JSON.stringify({
          code: "validation_error",
          message: "bad",
          retryable: false,
          request_id: "abc",
        }),
        { status: 400 },
      ),
    ) as unknown as typeof fetch;

    const { api, ApiClientError } = await import("@/lib/api");
    await expect(api.getPlan()).rejects.toBeInstanceOf(ApiClientError);
    try {
      await api.getPlan();
    } catch (err) {
      expect((err as InstanceType<typeof ApiClientError>).status).toBe(400);
      expect((err as InstanceType<typeof ApiClientError>).body.code).toBe("validation_error");
    }
  });

  it("returns parsed JSON for 2xx", async () => {
    global.fetch = vi.fn(async () =>
      new Response(JSON.stringify({ ok: true }), { status: 200 }),
    ) as unknown as typeof fetch;
    const { api } = await import("@/lib/api");
    const r = await api.listPayments();
    expect(r).toEqual({ ok: true });
  });

  it("returns undefined for 204 No Content", async () => {
    global.fetch = vi.fn(async () => new Response(null, { status: 204 })) as unknown as typeof fetch;
    const { api } = await import("@/lib/api");
    await expect(api.removePayment(1)).resolves.toBeUndefined();
  });

  it("falls back to a synthetic error body when JSON parse fails", async () => {
    global.fetch = vi.fn(async () => new Response("not json", { status: 500 })) as unknown as typeof fetch;
    const { api, ApiClientError } = await import("@/lib/api");
    try {
      await api.getPlan();
    } catch (err) {
      expect(err).toBeInstanceOf(ApiClientError);
      expect((err as InstanceType<typeof ApiClientError>).body.code).toBe("internal_error");
    }
  });
});
