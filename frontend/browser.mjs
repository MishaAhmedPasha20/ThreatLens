import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";
const browser = await chromium.launch({
  channel: "chrome",
  headless: true,
  args: ["--disable-background-networking", "--disable-sync"],
});
const dir = "../docs/demo";
await mkdir(dir, { recursive: true });
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 960 },
  });
  page.setDefaultTimeout(12000);
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.route("**/*", (r) =>
    new URL(r.request().url()).origin === "http://127.0.0.1:8000"
      ? r.continue()
      : r.abort(),
  );
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  const shot = async (name) => {
    await page.waitForTimeout(400);
    await page.screenshot({ path: dir + "/" + name + ".png", fullPage: true });
  };
  await page.goto("http://127.0.0.1:8000");
  await page.getByText("credential-a.py", { exact: true }).waitFor();
  await shot("overview");
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("mobile");
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await click("Open navigation");
  await click("Reports");
  await page.getByText("Export scan results").waitFor();
  await page.setViewportSize({ width: 1440, height: 1000 });
  await click("Overview");
  await click("credential-a.py");
  await click("Investigate");
  await page.getByRole("heading", { name: "Human review" }).waitFor();
  await page
    .getByLabel("Review note")
    .fill("Synthetic marker confirmed in the approved fixture.");
  await shot("review");
  await click("Save review");
  await page.getByText(/#1 · accept/).waitFor();
  await page.getByLabel("Disposition").selectOption("needs_review");
  await page.getByLabel("Review note").fill("Reopen for a second check.");
  await click("Save review");
  await page.getByText(/#2 · override/).waitFor();
  await click("Reports");
  for (const fmt of ["json", "md", "html", "sarif"]) {
    const url = await page
      .getByRole("link", { name: fmt.toUpperCase() })
      .getAttribute("href");
    const response = await page.request.get(new URL(url, page.url()).href);
    assert(response.ok());
    const body = await response.text();
    assert(body.includes("needs_review") && !body.includes("Reopen for"));
    await writeFile(dir + "/example." + fmt, body);
  }
  await click("Evaluation");
  await page.getByText("48 held-out cases").waitFor();
  await shot("evaluation");
  await page.getByRole("button", {name:/^Findings/}).click();
  await page.getByLabel("Search findings").fill("no-such-file");
  await page.getByText("No matching findings.").waitFor();
  await page.getByLabel("Search findings").fill("");
  await page.getByLabel("Filter findings").selectOption("reviewed");
  await click("credential-a.py");
  await click("Investigate again");
  await page.getByText(/#2 · override/).waitFor();
  await click("Repository");
  await click("Create snapshot");
  await click("Approve snapshot");
  await click("New scan");
  await page.getByText("Worker command").waitFor();
  await page.route("**/api/v1/repositories", r => r.fulfill({status:503,body:"{}"}));
  await click("Refresh workspace");
  await page.getByRole("alert").waitFor();
  assert.deepEqual(errors, []);
  console.log(
    "Browser passed: desktop, mobile, investigation, accept, override and four reports",
  );
} finally {
  await browser.close();
}
