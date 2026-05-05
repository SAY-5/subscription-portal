import { api, ApiClientError } from "@/lib/api";
import { getAccessTokenFromRequest } from "@/lib/auth";
import { formatCents, formatDate } from "@/lib/format";
import { ErrorState } from "@/components/ErrorState";
import { EmptyState } from "@/components/EmptyState";
import { PageHeading } from "@/components/PageHeading";
import { StatusPill } from "@/components/StatusPill";

export const dynamic = "force-dynamic";

export default async function PlanPage() {
  const token = getAccessTokenFromRequest();
  try {
    const sub = await api.getPlan(token);
    return (
      <section data-testid="plan-page">
        <PageHeading
          title="Your plan"
          description="A snapshot of your active subscription."
          actions={<StatusPill status={sub.status} />}
        />
        <div className="rounded-xl border border-ink-300/40 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <p className="text-sm uppercase tracking-wide text-ink-500">Plan</p>
              <p className="mt-1 text-2xl font-semibold" data-testid="plan-name">
                {sub.plan.name}
              </p>
              <p className="text-ink-500 capitalize">{sub.plan.tier}</p>
            </div>
            <div className="text-right">
              <p className="text-sm uppercase tracking-wide text-ink-500">Price</p>
              <p className="mt-1 text-2xl font-semibold" data-testid="plan-price">
                {formatCents(sub.plan.price_cents)}
              </p>
              <p className="text-ink-500">per {sub.plan.billing_cycle}</p>
            </div>
          </div>
          <hr className="my-5 border-ink-300/30" />
          <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <dt className="text-sm text-ink-500">Started</dt>
              <dd className="font-medium">{formatDate(sub.started_at)}</dd>
            </div>
            <div>
              <dt className="text-sm text-ink-500">Next renewal</dt>
              <dd className="font-medium" data-testid="plan-renewal">
                {formatDate(sub.current_period_end)}
              </dd>
            </div>
            <div className="sm:col-span-2">
              <dt className="text-sm text-ink-500">Features</dt>
              <dd>
                <ul className="mt-1 list-inside list-disc text-ink-700">
                  {sub.plan.features.map((f) => (
                    <li key={f}>{f}</li>
                  ))}
                </ul>
              </dd>
            </div>
          </dl>
        </div>
      </section>
    );
  } catch (err) {
    if (err instanceof ApiClientError && err.status === 404) {
      return (
        <section>
          <PageHeading title="Your plan" />
          <EmptyState
            title="No active subscription"
            body="Once you start a subscription it will appear here."
          />
        </section>
      );
    }
    return (
      <section>
        <PageHeading title="Your plan" />
        <ErrorState
          message={err instanceof Error ? err.message : "Could not load your plan."}
        />
      </section>
    );
  }
}
