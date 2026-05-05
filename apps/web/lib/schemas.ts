// Zod schemas shared between client-side form validation and server-side
// API route validation. Keeping them in one place avoids drift.
import { z } from "zod";

export const addressSchema = z.object({
  line1: z.string().min(1, "Address line 1 is required").max(200),
  line2: z.string().max(200).optional().default(""),
  city: z.string().min(1, "City is required").max(100),
  region: z.string().min(1, "Region is required").max(100),
  postal_code: z
    .string()
    .min(1, "Postal code is required")
    .max(20)
    .regex(/^[A-Za-z0-9\- ]+$/, "Postal code is invalid"),
  country: z.string().length(2, "Country must be a 2-letter code"),
});

export const deliveryPrefSchema = z.object({
  frequency: z.enum(["weekly", "biweekly", "monthly"]),
  preferred_dow: z.coerce.number().int().min(0).max(6),
  address: addressSchema,
});

export type DeliveryPrefInput = z.infer<typeof deliveryPrefSchema>;

export const rescheduleSchema = z.object({
  scheduled_for: z
    .string()
    .min(1, "Date is required")
    .refine((v) => !Number.isNaN(Date.parse(v)), "Invalid date")
    .refine((v) => {
      const d = new Date(v);
      const min = Date.now() + 24 * 60 * 60 * 1000;
      return d.getTime() >= min;
    }, "Must be at least 24 hours from now"),
});

export const addPaymentSchema = z.object({
  provider_token: z.string().min(1, "Token is required").max(128),
});
