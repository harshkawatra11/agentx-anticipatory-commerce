import { expect, test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const results = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "public", "results.json"), "utf-8"));

test("replaying a correction shows the struck value, the commit and the verified final check", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /dev-0003/ }).click();
  await expect(page.getByText(/Shown to the shopper at word 9 of 14/)).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText("corrected")).toBeVisible();
  await expect(page.getByText(/commit verified, no extra search/)).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText(/Size changed M to XS/)).toBeVisible();
});

test("benchmark numbers match outputs/results.json", async ({ page }) => {
  await page.goto("/benchmark");
  const s = results.dev.best.summary; // the page shows the submitted rule
  await expect(page.getByRole("heading", { level: 1 })).toContainText(s.score.toFixed(1));
  await expect(page.getByRole("heading", { level: 1 })).toContainText(`${s.requests} requests`);
  await expect(page.getByText(`baseline ${results.dev.baseline.summary.score.toFixed(1)}`).first()).toBeVisible();
});

test("a typed request is read word by word and committed", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("radio", { name: "Type a request" }).click();
  await page.getByRole("textbox").fill("show me olive Urbanyx size 6 UK slides not more than seven hundred nothing too flashy ");
  await expect(page.getByText(/Shown to the shopper at word/)).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText("sandals").first()).toBeVisible();
});

test("Strict follows a late size change without a wrong commit", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("radio", { name: "Type a request" }).click();
  await page.getByRole("radio", { name: "Strict (late corrections)" }).click();
  const reply = page.waitForResponse((r) => r.url().endsWith("/api/trace") && r.request().method() === "POST");
  await page.getByRole("textbox").fill("black Pacevo running shoes size 9 under 4000 please. actually size 10 ");
  const trace = await (await reply).json();
  expect(trace.policy).toBe("strict");
  expect(trace.final.size).toBe("10");
  if (trace.committed) expect(trace.committed.product.size).toBe("10");

  const card = page.locator("section").filter({ hasText: "Product shown to the shopper" });
  await expect(card.getByText("size 10")).toBeVisible();
  await expect(card.getByText("size 9")).toHaveCount(0);
});

test("the voice panel offers three providers and both languages", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("radio", { name: "Speak" }).click();
  for (const name of ["ElevenLabs", "Gnani", "Browser"]) await expect(page.getByRole("radio", { name })).toBeVisible();
  await expect(page.getByRole("radio", { name: "Hindi + English" })).toBeVisible();
  await expect(page.getByRole("button", { name: /Start speaking/ })).toBeVisible();
});

test("phone width has no horizontal scroll", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const route of ["/", "/benchmark", "/how-it-works"]) {
    await page.goto(route);
    await page.waitForTimeout(800);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow, route).toBeLessThanOrEqual(1);
  }
});
