"use client";

import { FormEvent, useState } from "react";
import { api, ApiClientError } from "@/lib/api";
import { Button } from "@/components/Button";
import { addPaymentSchema } from "@/lib/schemas";
import { brandLabel } from "@/lib/format";
import type { PaymentMethod } from "@/lib/types";

interface Props {
  initial: PaymentMethod[];
}

export function PaymentMethodsPanel({ initial }: Props) {
  const [methods, setMethods] = useState<PaymentMethod[]>(initial);
  const [adding, setAdding] = useState(false);
  const [token, setToken] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  async function add(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    const parsed = addPaymentSchema.safeParse({ provider_token: token });
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "Invalid token");
      return;
    }
    setAdding(true);
    try {
      const pm = await api.addPayment(parsed.data.provider_token);
      setMethods((list) => [...list, pm]);
      setToken("");
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.body.message);
      } else {
        setError("Could not add payment method.");
      }
    } finally {
      setAdding(false);
    }
  }

  async function setDefault(pm: PaymentMethod) {
    setError(null);
    setBusyId(pm.id);
    try {
      await api.setDefaultPayment(pm.id);
      setMethods((list) => list.map((m) => ({ ...m, is_default: m.id === pm.id })));
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.body.message);
      } else {
        setError("Could not change default.");
      }
    } finally {
      setBusyId(null);
    }
  }

  async function remove(pm: PaymentMethod) {
    setError(null);
    setBusyId(pm.id);
    const previous = methods;
    setMethods((list) => list.filter((m) => m.id !== pm.id));
    try {
      await api.removePayment(pm.id);
    } catch (err) {
      setMethods(previous);
      if (err instanceof ApiClientError) {
        setError(err.body.message);
      } else {
        setError("Could not remove payment method.");
      }
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="space-y-6" data-testid="payment-panel">
      {error ? (
        <p role="alert" className="text-sm text-red-600" data-testid="payment-error">
          {error}
        </p>
      ) : null}
      {methods.length === 0 ? (
        <p className="rounded-xl border border-dashed border-ink-300/60 bg-white p-6 text-center text-ink-500">
          No payment methods yet.
        </p>
      ) : (
        <ul className="space-y-3" data-testid="payment-list">
          {methods.map((m) => (
            <li
              key={m.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-ink-300/40 bg-white p-4 shadow-sm"
              data-testid={`payment-${m.id}`}
            >
              <div>
                <p className="font-medium">
                  {brandLabel(m.brand)} ····{m.last4}
                </p>
                <p className="text-xs text-ink-500">
                  {m.is_default ? "Default" : "Backup"}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                {!m.is_default ? (
                  <Button
                    variant="secondary"
                    onClick={() => setDefault(m)}
                    disabled={busyId === m.id}
                    data-testid={`make-default-${m.id}`}
                  >
                    Make default
                  </Button>
                ) : null}
                <Button
                  variant="danger"
                  onClick={() => remove(m)}
                  disabled={busyId === m.id}
                  data-testid={`remove-${m.id}`}
                >
                  Remove
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}

      <form
        onSubmit={add}
        className="space-y-3 rounded-xl border border-ink-300/40 bg-white p-5"
        data-testid="add-payment-form"
      >
        <h2 className="text-base font-semibold">Add a payment method</h2>
        <p className="text-sm text-ink-500">
          In production this token would come from a tokenisation widget (e.g. Stripe Elements).
          The mock provider accepts any non-empty string.
        </p>
        <label className="block text-sm">
          <span className="text-ink-700">Provider token</span>
          <input
            type="text"
            value={token}
            onChange={(e) => setToken(e.target.value)}
            className="mt-1 block w-full rounded-md border border-ink-300/60 px-3 py-2 text-base"
            data-testid="provider-token"
            placeholder="tok_test_xxx"
          />
        </label>
        <Button type="submit" disabled={adding} data-testid="add-payment-submit">
          {adding ? "Adding…" : "Add card"}
        </Button>
      </form>
    </div>
  );
}
