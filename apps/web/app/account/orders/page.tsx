import { api, ApiClientError } from "@/lib/api";
import { getAccessTokenFromRequest } from "@/lib/auth";
import { ErrorState } from "@/components/ErrorState";
import { EmptyState } from "@/components/EmptyState";
import { PageHeading } from "@/components/PageHeading";
import { OrdersList } from "./OrdersList";

export const dynamic = "force-dynamic";

export default async function OrdersPage() {
  const token = getAccessTokenFromRequest();
  try {
    const orders = await api.listOrders(token);
    if (orders.results.length === 0) {
      return (
        <section>
          <PageHeading title="Upcoming orders" />
          <EmptyState
            title="No orders yet"
            body="Your scheduled orders will appear here."
          />
        </section>
      );
    }
    return (
      <section data-testid="orders-page">
        <PageHeading
          title="Upcoming orders"
          description="Skip or reschedule any scheduled order."
        />
        <OrdersList initial={orders.results} />
      </section>
    );
  } catch (err) {
    if (err instanceof ApiClientError && err.status === 404) {
      return (
        <section>
          <PageHeading title="Upcoming orders" />
          <EmptyState title="No orders yet" />
        </section>
      );
    }
    return (
      <section>
        <PageHeading title="Upcoming orders" />
        <ErrorState message={err instanceof Error ? err.message : undefined} />
      </section>
    );
  }
}
