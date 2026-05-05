import { api } from "@/lib/api";
import { getAccessTokenFromRequest } from "@/lib/auth";
import { ErrorState } from "@/components/ErrorState";
import { PageHeading } from "@/components/PageHeading";
import { PaymentMethodsPanel } from "./PaymentMethodsPanel";

export const dynamic = "force-dynamic";

export default async function PaymentPage() {
  const token = getAccessTokenFromRequest();
  try {
    const methods = await api.listPayments(token);
    return (
      <section data-testid="payment-page">
        <PageHeading
          title="Payment methods"
          description="Add, remove, or change your default card. We never store the raw card number."
        />
        <PaymentMethodsPanel initial={methods} />
      </section>
    );
  } catch (err) {
    return (
      <section>
        <PageHeading title="Payment methods" />
        <ErrorState message={err instanceof Error ? err.message : undefined} />
      </section>
    );
  }
}
