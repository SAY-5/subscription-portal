// Domain types — kept hand-written to keep the project self-contained without
// requiring a generated client. Mirror the backend API shape.

export type BillingCycle = "weekly" | "monthly" | "quarterly" | "yearly";
export type PlanTier = "basic" | "standard" | "premium";

export interface Plan {
  id: number;
  name: string;
  tier: PlanTier;
  price_cents: number;
  price: string;
  billing_cycle: BillingCycle;
  features: string[];
}

export type SubscriptionStatus = "active" | "paused" | "cancelled" | "past_due";

export interface Subscription {
  id: number;
  plan: Plan;
  status: SubscriptionStatus;
  started_at: string;
  current_period_end: string;
  cancel_at_period_end: boolean;
}

export type DeliveryFrequency = "weekly" | "biweekly" | "monthly";

export interface Address {
  line1: string;
  line2?: string;
  city: string;
  region: string;
  postal_code: string;
  country: string;
}

export interface DeliveryPreference {
  frequency: DeliveryFrequency;
  preferred_dow: number;
  address: Address;
  updated_at: string;
}

export type OrderStatus = "scheduled" | "skipped" | "shipped" | "cancelled";

export interface Order {
  id: number;
  status: OrderStatus;
  scheduled_for: string;
  total_cents: number;
}

export interface OrderListResponse {
  next: string | null;
  previous: string | null;
  results: Order[];
}

export type CardBrand = "visa" | "mastercard" | "amex" | "discover" | "unknown";

export interface PaymentMethod {
  id: number;
  provider: string;
  brand: CardBrand;
  last4: string;
  is_default: boolean;
  created_at: string;
}

export interface ApiError {
  code: string;
  message: string;
  retryable: boolean;
  request_id: string;
  fields?: Record<string, string[]>;
}
