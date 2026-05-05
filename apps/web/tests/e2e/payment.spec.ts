import { expect, test } from "@playwright/test";

test.describe("payment methods", () => {
  test("can add a new payment method", async ({ page }) => {
    await page.goto("/account/payment");
    await expect(page.getByTestId("payment-page")).toBeVisible();
    await page.getByTestId("provider-token").fill("tok_test_e2e");
    await page.getByTestId("add-payment-submit").click();
    await expect(page.locator('[data-testid="payment-list"] li')).toHaveCount(2);
  });

  test("shows an error when token is empty", async ({ page }) => {
    await page.goto("/account/payment");
    await page.getByTestId("add-payment-submit").click();
    await expect(page.getByTestId("payment-error")).toBeVisible();
  });
});
