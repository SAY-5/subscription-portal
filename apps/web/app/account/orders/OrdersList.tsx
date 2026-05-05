"use client";

import { useState } from "react";
import { api, ApiClientError } from "@/lib/api";
import { Button } from "@/components/Button";
import { StatusPill } from "@/components/StatusPill";
import { formatCents, formatDate } from "@/lib/format";
import { rescheduleSchema } from "@/lib/schemas";
import type { Order } from "@/lib/types";

interface Props {
  initial: Order[];
}

export function OrdersList({ initial }: Props) {
  const [orders, setOrders] = useState<Order[]>(initial);
  const [pending, setPending] = useState<Record<number, boolean>>({});
  const [error, setError] = useState<string | null>(null);
  const [reschedulingId, setReschedulingId] = useState<number | null>(null);
  const [rescheduleDate, setRescheduleDate] = useState("");

  function setBusy(id: number, busy: boolean) {
    setPending((p) => ({ ...p, [id]: busy }));
  }

  async function skip(order: Order) {
    setError(null);
    const previous = orders;
    // Optimistic update.
    setOrders((list) =>
      list.map((o) => (o.id === order.id ? { ...o, status: "skipped" } : o)),
    );
    setBusy(order.id, true);
    try {
      const updated = await api.skipOrder(order.id);
      setOrders((list) => list.map((o) => (o.id === updated.id ? updated : o)));
    } catch (err) {
      // Roll back.
      setOrders(previous);
      if (err instanceof ApiClientError) {
        setError(err.body.message);
      } else {
        setError("Could not skip the order. Try again.");
      }
    } finally {
      setBusy(order.id, false);
    }
  }

  async function reschedule(order: Order) {
    setError(null);
    const parsed = rescheduleSchema.safeParse({ scheduled_for: rescheduleDate });
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "Invalid date");
      return;
    }
    setBusy(order.id, true);
    try {
      const updated = await api.rescheduleOrder(order.id, new Date(rescheduleDate).toISOString());
      setOrders((list) => list.map((o) => (o.id === updated.id ? updated : o)));
      setReschedulingId(null);
      setRescheduleDate("");
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.body.message);
      } else {
        setError("Could not reschedule.");
      }
    } finally {
      setBusy(order.id, false);
    }
  }

  return (
    <div className="space-y-3" data-testid="orders-list">
      {error ? (
        <p role="alert" className="text-sm text-red-600" data-testid="orders-error">
          {error}
        </p>
      ) : null}
      <ul className="space-y-3">
        {orders.map((o) => {
          const busy = !!pending[o.id];
          const canAct = o.status === "scheduled";
          return (
            <li
              key={o.id}
              className="rounded-xl border border-ink-300/40 bg-white p-4 shadow-sm sm:p-5"
              data-testid={`order-${o.id}`}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <p className="text-sm text-ink-500">Scheduled for</p>
                  <p className="text-lg font-semibold">{formatDate(o.scheduled_for)}</p>
                  <p className="mt-1 text-sm text-ink-500">{formatCents(o.total_cents)}</p>
                </div>
                <StatusPill status={o.status} />
              </div>
              {canAct ? (
                <div className="mt-4 flex flex-wrap gap-2">
                  <Button
                    variant="secondary"
                    onClick={() => skip(o)}
                    disabled={busy}
                    data-testid={`skip-${o.id}`}
                  >
                    {busy ? "Skipping…" : "Skip"}
                  </Button>
                  <Button
                    variant="secondary"
                    onClick={() => {
                      setReschedulingId(o.id);
                      setRescheduleDate("");
                    }}
                    disabled={busy}
                    data-testid={`reschedule-${o.id}`}
                  >
                    Reschedule
                  </Button>
                </div>
              ) : null}
              {reschedulingId === o.id ? (
                <div className="mt-4 grid grid-cols-1 items-end gap-3 sm:grid-cols-[1fr_auto_auto]">
                  <label className="text-sm">
                    <span className="text-ink-700">New date</span>
                    <input
                      type="date"
                      value={rescheduleDate}
                      onChange={(e) => setRescheduleDate(e.target.value)}
                      className="mt-1 block w-full rounded-md border border-ink-300/60 px-3 py-2 text-base"
                      data-testid={`reschedule-input-${o.id}`}
                      min={new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString().slice(0, 10)}
                    />
                  </label>
                  <Button
                    onClick={() => reschedule(o)}
                    disabled={busy}
                    data-testid={`reschedule-confirm-${o.id}`}
                  >
                    Confirm
                  </Button>
                  <Button
                    variant="ghost"
                    onClick={() => {
                      setReschedulingId(null);
                      setRescheduleDate("");
                    }}
                  >
                    Cancel
                  </Button>
                </div>
              ) : null}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
