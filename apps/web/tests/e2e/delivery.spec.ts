import { expect, test } from "@playwright/test";

test.describe("delivery preferences", () => {
  test("submits valid changes", async ({ page }) => {
    await page.goto("/account/delivery");
    await expect(page.getByTestId("delivery-form")).toBeVisible();
    // Click the visible "biweekly" radio chip.
    await page.getByText("biweekly", { exact: true }).click();
    await page.getByTestId("address-city").fill("Austin");
    await page.getByTestId("delivery-save").click();
    await expect(page.getByTestId("form-success")).toBeVisible();
  });

  test("shows errors for invalid form data", async ({ page }) => {
    await page.goto("/account/delivery");
    await page.getByTestId("address-line1").fill("");
    await page.getByTestId("address-city").fill("");
    await page.getByTestId("delivery-save").click();
    await expect(page.locator("text=is required").first()).toBeVisible();
  });
});
