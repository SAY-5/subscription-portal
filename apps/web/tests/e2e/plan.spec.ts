import { expect, test } from "@playwright/test";

test.describe("plan page", () => {
  test("shows the active plan and renewal date", async ({ page }) => {
    await page.goto("/account/plan");
    await expect(page.getByTestId("plan-page")).toBeVisible();
    await expect(page.getByTestId("plan-name")).toHaveText("Standard");
    await expect(page.getByTestId("plan-price")).toContainText("$");
    await expect(page.getByTestId("plan-renewal")).not.toBeEmpty();
  });

  test("nav lets you reach all account pages", async ({ page }) => {
    await page.goto("/account/plan");
    await page.getByRole("link", { name: "Delivery" }).click();
    await expect(page).toHaveURL(/\/account\/delivery/);
    await page.getByRole("link", { name: "Orders" }).click();
    await expect(page).toHaveURL(/\/account\/orders/);
    await page.getByRole("link", { name: "Payment" }).click();
    await expect(page).toHaveURL(/\/account\/payment/);
  });
});
