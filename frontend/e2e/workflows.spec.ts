import { expect, test } from "@playwright/test";
import { NEW_PASSWORD, createFpo, expectNoSidewaysScroll, firstSignIn, signIn, t } from "./helpers";

// Every page in the menu, with the heading it must show (English catalog, the same text the site uses)
const PAGES: [string, string][] = [
  ["/en", "Welcome"],
  ["/en/members", t.members.title],
  ["/en/lots", t.lots.title],
  ["/en/prices", t.prices.title],
  ["/en/models", t.models.title],
  ["/en/plans", t.plans.title],
  ["/en/contacts", t.contacts.title],
  ["/en/messages", t.messages.title],
  ["/en/sales", t.sales.title],
  ["/en/devices", t.devices.title],
  ["/en/users", t.users.title],
  ["/en/status", t.app.name], // public page: the brand is its h1, "System status" its section
];

test("a wrong password is refused with a message and no session", async ({ page }) => {
  const { username } = createFpo("wrong");
  await signIn(page, username, "not the password at all");
  await expect(page.getByText(t.signIn.failed)).toBeVisible();
  await page.goto("/en/members");
  await expect(page).toHaveURL(/\/en\/sign-in$/);
});

test("first sign-in forces a new password; every page loads without errors or sideways scroll", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(`${page.url()}: ${e.message}`));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(`${page.url()}: ${m.text()}`);
  });
  await firstSignIn(page, "pages");
  for (const [path, heading] of PAGES) {
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 }), path).toContainText(heading);
    await expect(page.locator("footer.build"), path).toContainText("Build ");
    await expectNoSidewaysScroll(page);
  }
  expect(errors).toEqual([]);
});

test("add a member, register a lot for them, and see its exact stock", async ({ page }) => {
  await firstSignIn(page, "lots");
  const name = `Fictional Farmer ${Date.now() % 100000}`;
  await page.goto("/en/members");
  await page.getByLabel(t.members.name).fill(name);
  await page.getByLabel(t.members.village).fill("Fictional village");
  await page.getByRole("button", { name: t.members.submit }).click();
  await expect(page.getByRole("cell", { name })).toBeVisible();
  await expectNoSidewaysScroll(page);

  await page.goto("/en/lots");
  await page.getByLabel(t.lots.member).selectOption({ label: name });
  const commodity = page.getByLabel(t.lots.commodity);
  const first = await commodity.locator("option:not([value=''])").first().getAttribute("value");
  expect(first, "a commodity must exist (seed the fixture prices first)").toBeTruthy();
  await commodity.selectOption(first!);
  await page.getByLabel(t.lots.quantity).fill("1250.000");
  await page.getByRole("button", { name: t.lots.submit }).click();
  const row = page.getByRole("row").filter({ hasText: name });
  await expect(row).toContainText("1250.000");
  await expectNoSidewaysScroll(page);
});

test("switch to Punjabi and back, then sign out", async ({ page }) => {
  await firstSignIn(page, "lang");
  await page.getByRole("button", { name: /ਪੰਜਾਬੀ/ }).first().click();
  await expect(page).toHaveURL(/\/pa(\/|$)/);
  await expect(page.locator("html")).toHaveAttribute("lang", "pa");
  await expect(page.locator("footer.build")).toContainText("ਬਿਲਡ");
  await expectNoSidewaysScroll(page);
  await page.getByRole("button", { name: "English" }).first().click();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await page.getByRole("button", { name: t.shell.signOut }).click();
  await expect(page).toHaveURL(/\/en\/sign-in$/);
  await page.goto("/en/lots");
  await expect(page).toHaveURL(/\/en\/sign-in$/);
});

test("the new password works for the next sign-in", async ({ page }) => {
  const username = await firstSignIn(page, "again");
  await page.getByRole("button", { name: t.shell.signOut }).click();
  // BUG-010: signing out navigates to the sign-in page by itself; wait for it, or signIn's own page.goto collides
  // with it ("navigation interrupted by another navigation" / ERR_ABORTED at either viewport)
  await expect(page).toHaveURL(/\/en\/sign-in$/);
  await signIn(page, username, NEW_PASSWORD);
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Welcome");
});

test("placing a sensor saves once per click, says what was saved, and the form keeps the current placement (BUG-012)", async ({ page }) => {
  await firstSignIn(page, "place");
  const id = `kn-e2e-${Date.now() % 10000000}`;
  await page.goto("/en/devices");
  await page.getByLabel(t.devices.deviceId).fill(id);
  await page.getByRole("button", { name: t.devices.submit }).click();
  const card = page.locator("section.card").filter({ has: page.getByRole("heading", { name: id }) });
  await expect(card).toBeVisible();

  let posts = 0;
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().endsWith(`/devices/${id}/assignments`)) posts += 1;
  });
  await card.getByLabel(t.devices.placement).selectOption("AMBIENT");
  await card.getByRole("button", { name: t.devices.apply }).dblclick();
  const saved = t.devices.placedOk
    .replace("{placement}", t.devices.placements.AMBIENT)
    .replace("{crop}", t.devices.crops.PADDY)
    .replace("{interval}", "300");
  await expect(card.getByRole("status")).toHaveText(saved);
  expect(posts).toBe(1);
  await expect(card).toContainText(t.devices.placements.AMBIENT);

  await page.reload();
  const again = page.locator("section.card").filter({ has: page.getByRole("heading", { name: id }) });
  await expect(again.getByLabel(t.devices.placement)).toHaveValue("AMBIENT");
  await expectNoSidewaysScroll(page);
});

test("hold-or-sell advice for a lot is information only and says why (holdsell/v1)", async ({ page }) => {
  await firstSignIn(page, "hold");
  const name = `Fictional Holder ${Date.now() % 100000}`;
  await page.goto("/en/members");
  await page.getByLabel(t.members.name).fill(name);
  await page.getByRole("button", { name: t.members.submit }).click();
  await expect(page.getByRole("cell", { name })).toBeVisible();
  await page.goto("/en/lots");
  await page.getByLabel(t.lots.member).selectOption({ label: name });
  const commodity = page.getByLabel(t.lots.commodity);
  await commodity.selectOption((await commodity.locator("option:not([value=''])").first().getAttribute("value"))!);
  await page.getByLabel(t.lots.variety).fill("1121");
  await page.getByLabel(t.lots.quantity).fill("700.000");
  await page.getByRole("button", { name: t.lots.submit }).click();
  await expect(page.getByRole("row").filter({ hasText: name })).toContainText("700.000");

  const panel = page.locator("section.card").filter({ has: page.getByRole("heading", { name: t.holdSell.title }) });
  await panel.getByLabel(t.holdSell.transport).fill("35.00");
  await panel.getByRole("button", { name: t.holdSell.submit }).click();
  await expect(panel.getByTestId("hold-sell-recommendation")).toHaveText(t.holdSell.rec.NO_RELIABLE_SIGNAL);
  await expect(panel).toContainText(t.holdSell.label);
  await expect(panel).toContainText(t.holdSell.notes.STORAGE_UNMONITORED);
  await expectNoSidewaysScroll(page);
});
