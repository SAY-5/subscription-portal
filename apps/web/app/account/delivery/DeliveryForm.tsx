"use client";

import { FormEvent, useState } from "react";
import { api, ApiClientError } from "@/lib/api";
import { Button } from "@/components/Button";
import type { DeliveryPreference } from "@/lib/types";
import { deliveryPrefSchema } from "@/lib/schemas";

interface Props {
  initial: DeliveryPreference;
}

const DOW = [
  { v: 0, label: "Mon" },
  { v: 1, label: "Tue" },
  { v: 2, label: "Wed" },
  { v: 3, label: "Thu" },
  { v: 4, label: "Fri" },
  { v: 5, label: "Sat" },
  { v: 6, label: "Sun" },
];

export function DeliveryForm({ initial }: Props) {
  const [pref, setPref] = useState<DeliveryPreference>(initial);
  const [saving, setSaving] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [savedAt, setSavedAt] = useState<string | null>(null);

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErrors({});
    setSavedAt(null);
    const parsed = deliveryPrefSchema.safeParse({
      frequency: pref.frequency,
      preferred_dow: pref.preferred_dow,
      address: pref.address,
    });
    if (!parsed.success) {
      const map: Record<string, string> = {};
      for (const issue of parsed.error.issues) {
        map[issue.path.join(".")] = issue.message;
      }
      setErrors(map);
      return;
    }
    setSaving(true);
    try {
      const updated = await api.updateDelivery(parsed.data);
      setPref(updated);
      setSavedAt(updated.updated_at);
    } catch (err) {
      if (err instanceof ApiClientError) {
        setErrors({ _root: err.body.message });
      } else {
        setErrors({ _root: "Could not save delivery preferences." });
      }
    } finally {
      setSaving(false);
    }
  }

  function setAddress<K extends keyof DeliveryPreference["address"]>(
    key: K,
    value: DeliveryPreference["address"][K],
  ) {
    setPref((p) => ({ ...p, address: { ...p.address, [key]: value } }));
  }

  return (
    <form
      onSubmit={onSubmit}
      className="space-y-6 rounded-xl border border-ink-300/40 bg-white p-6 shadow-sm"
      data-testid="delivery-form"
    >
      <fieldset className="space-y-2">
        <legend className="text-sm font-medium">Frequency</legend>
        <div className="flex flex-wrap gap-2">
          {(["weekly", "biweekly", "monthly"] as const).map((opt) => (
            <label
              key={opt}
              className={`min-touch cursor-pointer rounded-md border px-3 py-2 text-sm capitalize ${
                pref.frequency === opt
                  ? "border-accent-500 bg-accent-500 text-white"
                  : "border-ink-300/60 bg-white text-ink-700"
              }`}
            >
              <input
                type="radio"
                name="frequency"
                value={opt}
                checked={pref.frequency === opt}
                onChange={() => setPref((p) => ({ ...p, frequency: opt }))}
                className="sr-only"
              />
              {opt}
            </label>
          ))}
        </div>
        {errors.frequency ? <p className="text-xs text-red-600">{errors.frequency}</p> : null}
      </fieldset>

      <fieldset className="space-y-2">
        <legend className="text-sm font-medium">Preferred day of week</legend>
        <div className="flex flex-wrap gap-2">
          {DOW.map((d) => (
            <label
              key={d.v}
              className={`min-touch cursor-pointer rounded-md border px-3 py-2 text-sm ${
                pref.preferred_dow === d.v
                  ? "border-accent-500 bg-accent-500 text-white"
                  : "border-ink-300/60 bg-white text-ink-700"
              }`}
            >
              <input
                type="radio"
                name="preferred_dow"
                value={d.v}
                checked={pref.preferred_dow === d.v}
                onChange={() => setPref((p) => ({ ...p, preferred_dow: d.v }))}
                className="sr-only"
              />
              {d.label}
            </label>
          ))}
        </div>
        {errors.preferred_dow ? (
          <p className="text-xs text-red-600">{errors.preferred_dow}</p>
        ) : null}
      </fieldset>

      <fieldset className="space-y-3">
        <legend className="text-sm font-medium">Shipping address</legend>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label className="block text-sm sm:col-span-2">
            <span className="text-ink-700">Address line 1</span>
            <input
              type="text"
              value={pref.address.line1}
              onChange={(e) => setAddress("line1", e.target.value)}
              className="mt-1 block w-full rounded-md border border-ink-300/60 px-3 py-2 text-base"
              data-testid="address-line1"
            />
            {errors["address.line1"] ? (
              <p className="text-xs text-red-600">{errors["address.line1"]}</p>
            ) : null}
          </label>
          <label className="block text-sm sm:col-span-2">
            <span className="text-ink-700">Address line 2</span>
            <input
              type="text"
              value={pref.address.line2 ?? ""}
              onChange={(e) => setAddress("line2", e.target.value)}
              className="mt-1 block w-full rounded-md border border-ink-300/60 px-3 py-2 text-base"
            />
          </label>
          <label className="block text-sm">
            <span className="text-ink-700">City</span>
            <input
              type="text"
              value={pref.address.city}
              onChange={(e) => setAddress("city", e.target.value)}
              className="mt-1 block w-full rounded-md border border-ink-300/60 px-3 py-2 text-base"
              data-testid="address-city"
            />
            {errors["address.city"] ? (
              <p className="text-xs text-red-600">{errors["address.city"]}</p>
            ) : null}
          </label>
          <label className="block text-sm">
            <span className="text-ink-700">Region / State</span>
            <input
              type="text"
              value={pref.address.region}
              onChange={(e) => setAddress("region", e.target.value)}
              className="mt-1 block w-full rounded-md border border-ink-300/60 px-3 py-2 text-base"
            />
            {errors["address.region"] ? (
              <p className="text-xs text-red-600">{errors["address.region"]}</p>
            ) : null}
          </label>
          <label className="block text-sm">
            <span className="text-ink-700">Postal code</span>
            <input
              type="text"
              value={pref.address.postal_code}
              onChange={(e) => setAddress("postal_code", e.target.value)}
              className="mt-1 block w-full rounded-md border border-ink-300/60 px-3 py-2 text-base"
            />
            {errors["address.postal_code"] ? (
              <p className="text-xs text-red-600">{errors["address.postal_code"]}</p>
            ) : null}
          </label>
          <label className="block text-sm">
            <span className="text-ink-700">Country (2-letter)</span>
            <input
              type="text"
              maxLength={2}
              value={pref.address.country}
              onChange={(e) => setAddress("country", e.target.value.toUpperCase())}
              className="mt-1 block w-full rounded-md border border-ink-300/60 px-3 py-2 text-base uppercase"
            />
            {errors["address.country"] ? (
              <p className="text-xs text-red-600">{errors["address.country"]}</p>
            ) : null}
          </label>
        </div>
      </fieldset>

      {errors._root ? (
        <p role="alert" className="text-sm text-red-600" data-testid="form-error">
          {errors._root}
        </p>
      ) : null}
      {savedAt ? (
        <p className="text-sm text-emerald-700" data-testid="form-success">
          Saved.
        </p>
      ) : null}

      <div>
        <Button type="submit" disabled={saving} data-testid="delivery-save">
          {saving ? "Saving…" : "Save preferences"}
        </Button>
      </div>
    </form>
  );
}
