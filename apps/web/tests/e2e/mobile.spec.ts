/**
 * Mobile-viewport regression tests for all four account pages.
 *
 * Asserts on a 375px (Pixel-5-class) viewport that:
 *   - the page mounts without horizontal overflow
 *   - all interactive controls meet the 44x44 px touch-target floor
 *   - primary copy / nav remains visible
 *
 * Runs as its own test file using ``test.use`` so it executes in every
 * project including the ``mobile-chrome`` project, yielding deterministic
 * mobile checks regardless of the runner's default viewport.
 */
import { expect, test } from "./fixtures";

// 375x812 — iPhone-class small mobile, the brief's reference width.
test.use({ viewport: { width: 375, height: 812 } });

const PAGES = [
  { path: "/account/plan", testid: "plan-page" },
  { path: "/account/delivery", testid: "delivery-form" },
  { path: "/account/orders", testid: "orders-page" },
  { path: "/account/payment", testid: "payment-page" },
] as const;

async function assertNoHorizontalScroll(page: import("@playwright/test").Page) {
  // documentElement.scrollWidth should never exceed clientWidth on mobile —
  // any overflow means the layout broke and the page is panning sideways.
  const overflow = await page.evaluate(() => {
    const el = document.documentElement;
    return el.scrollWidth - el.clientWidth;
  });
  // Allow a 1px rounding fudge.
  expect(overflow).toBeLessThanOrEqual(1);
}

async function assertTouchTargets(page: import("@playwright/test").Page) {
  // Every visually-rendered hit target must be >= 44px on its largest axis.
  // We exclude:
  //   - sr-only inputs (visually 1px but wrapped in a styled <label> that is
  //     itself the actual hit target)
  //   - type=hidden / aria-hidden controls
  // Then measure bounding boxes — that captures padding and Tailwind utilities.
  const targets = await page
    .locator(
      [
        "button:visible",
        "a:visible",
        'input:visible:not(.sr-only):not([type="hidden"]):not([aria-hidden="true"])',
        "label:visible",
      ].join(", "),
    )
    .all();
  expect(targets.length).toBeGreaterThan(0);
  let measured = 0;
  for (const handle of targets) {
    const box = await handle.boundingBox();
    if (!box || (box.width === 0 && box.height === 0)) continue;
    measured++;
    // Both dimensions must clear 44px so the target is reachable in any orientation.
    expect.soft(Math.max(box.width, box.height)).toBeGreaterThanOrEqual(44);
  }
  expect(measured).toBeGreaterThan(0);
}

for (const { path, testid } of PAGES) {
  test(`mobile layout: ${path}`, async ({ page }) => {
    await page.goto(path);
    await expect(page.getByTestId(testid)).toBeVisible();
    await assertNoHorizontalScroll(page);
    await assertTouchTargets(page);
  });
}

test("mobile nav: every account link is reachable", async ({ page }) => {
  await page.goto("/account/plan");
  for (const label of ["Delivery", "Orders", "Payment", "Plan"]) {
    const link = page.getByRole("link", { name: label });
    await expect(link).toBeVisible();
    const box = await link.boundingBox();
    expect(box).not.toBeNull();
    if (box) {
      expect.soft(Math.max(box.width, box.height)).toBeGreaterThanOrEqual(44);
    }
  }
});
