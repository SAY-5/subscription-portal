import { test as base } from "@playwright/test";

// Shared fixture that resets the in-process mock backend before every test
// so the suite is order-independent regardless of which browser project runs.
export const test = base.extend({
  page: async ({ page, baseURL }, use) => {
    const url = (baseURL ?? "http://localhost:3000") + "/api/mock/reset";
    await page.request.post(url);
    await use(page);
  },
});

export { expect } from "@playwright/test";
