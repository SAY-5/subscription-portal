import { api, ApiClientError } from "@/lib/api";
import { getAccessTokenFromRequest } from "@/lib/auth";
import { ErrorState } from "@/components/ErrorState";
import { EmptyState } from "@/components/EmptyState";
import { PageHeading } from "@/components/PageHeading";
import { DeliveryForm } from "./DeliveryForm";

export const dynamic = "force-dynamic";

export default async function DeliveryPage() {
  const token = getAccessTokenFromRequest();
  try {
    const pref = await api.getDelivery(token);
    return (
      <section data-testid="delivery-page">
        <PageHeading
          title="Delivery preferences"
          description="Update how often and where we deliver."
        />
        <DeliveryForm initial={pref} />
      </section>
    );
  } catch (err) {
    if (err instanceof ApiClientError && err.status === 404) {
      return (
        <section>
          <PageHeading title="Delivery preferences" />
          <EmptyState
            title="No active subscription"
            body="Start a subscription to set your delivery preferences."
          />
        </section>
      );
    }
    return (
      <section>
        <PageHeading title="Delivery preferences" />
        <ErrorState message={err instanceof Error ? err.message : undefined} />
      </section>
    );
  }
}
