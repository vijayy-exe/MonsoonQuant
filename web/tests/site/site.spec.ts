import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  const problems: string[] = [];
  page.on("pageerror", (e) => problems.push(e.message));
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  expect(problems).toEqual([]);
});

test("simulates the season and shows what happened", async ({ page }) => {
  const lab = page.locator(".lab");
  await expect(lab.getByText(/Worked out on your device/)).toBeVisible({ timeout: 20_000 });
  await expect(lab.locator(".big").first()).toHaveText(/₹\d\d,\d{3}/);
  await lab.getByRole("button", { name: "Show what really happened" }).click();
  await expect(lab.locator(".outcome")).toContainText("Chennai's index stood at");
});

test("the end of a settled month leaves nothing to simulate", async ({ page }) => {
  const lab = page.locator(".lab");
  await lab.getByRole("button", { name: "October" }).click();
  await lab.getByRole("slider").press("End");
  await expect(lab.locator(".big").first()).toHaveText(/₹\d\d,\d{3}/);
  await expect(lab.getByText("Simulating")).toHaveCount(0);
});

test("a wet-weather loser buys and a farm sells", async ({ page }) => {
  const hedge = page.locator(".hedge");
  await expect(hedge.locator(".big").first()).toHaveText(/^Buy/);
  await hedge.getByRole("button", { name: /rain-fed farm/ }).click();
  await expect(hedge.locator(".big").first()).toHaveText(/^Sell/);
});

test("the seals hold, and a changed forecast is caught", async ({ page }) => {
  const status = page.locator(".ledger").getByRole("status");
  await page.getByRole("button", { name: "Check the seals" }).click();
  await expect(status).toContainText("exactly as published");
  await page.getByRole("button", { name: "Try to cheat" }).click();
  await expect(status).toContainText("Caught");
});

test("fits a phone", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(over).toBeLessThanOrEqual(0);
});
