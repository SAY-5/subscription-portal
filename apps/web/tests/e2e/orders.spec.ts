import { expect, test } from "@playwright/test";

test.describe("orders page", () => {
  test("can skip a scheduled order", async ({ page }) => {
    await page.goto("/account/orders");
    await expect(page.getByTestId("orders-page")).toBeVisible();
    const skipBtn = page.getByTestId("skip-102");
    await skipBtn.click();
    await expect(page.locator('[data-testid="order-102"] >> text=skipped')).toBeVisible();
  });

  test("rejects past dates when rescheduling", async ({ page }) => {
    await page.goto("/account/orders");
    await page.getByTestId("reschedule-103").click();
    const past = new Date(Date.now() - 86_400_000).toISOString().slice(0, 10);
    await page.getByTestId("reschedule-input-103").fill(past);
    await page.getByTestId("reschedule-confirm-103").click();
    await expect(page.getByTestId("orders-error")).toBeVisible();
  });
});
