/* Optional developer check. Requires an existing Playwright and Chromium. */
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function walk(browser, url, width) {
  const page = await browser.newPage({ viewport: {width, height: 900} });
  const failures = [];
  page.on("pageerror", error => failures.push(String(error)));
  page.on("request", request => {
    if (new URL(request.url()).origin !== url.origin) failures.push(request.url());
  });
  await page.goto(url.href, { waitUntil: "networkidle" });
  assert.match(await page.locator(".supply").innerText(), /In stock\s+3 packets available/i);
  assert.match(await page.locator(".request").innerText(), /Your request\s+No pending request/i);
  await page.keyboard.press("Tab");
  await page.locator("[data-act=preview]").click();
  await page.locator("#order").filter({hasText:"Preview pending"}).waitFor({timeout:3000});
  assert.equal(await page.locator("#stock").innerText(), "3");
  await page.locator("[data-act=reset]").press("Enter");
  await page.waitForFunction(() => document.getElementById("status").textContent.startsWith("New exercise"));
  if (process.env.CAPTURE_DIR) {
    await page.screenshot({path: process.env.CAPTURE_DIR + "/seed-" + width + ".png", fullPage: true});
  }
  const cdp = await page.context().newCDPSession(page);
  const initial = await cdp.send("Accessibility.getFullAXTree");
  assert.equal(initial.nodes.filter(n => n.role.value === "button").length, 18);
  await page.locator("summary").first().press("Enter");
  const {nodes} = await cdp.send("Accessibility.getFullAXTree");
  const buttons = nodes.filter(n => n.role.value === "button");
  assert.equal(buttons.length, 20);
  assert(buttons.every(n => n.name.value));
  const status = nodes.find(n => n.role.value === "status");
  assert(status.properties.some(p => p.name === "live" && p.value.value === "polite"));

  async function visible() {
    const info = await page.evaluate(() => {
      const el = document.activeElement;
      const b = el.getBoundingClientRect();
      const hit = document.elementFromPoint(b.x + b.width/2, b.y + b.height/2);
      return {target: el.dataset.act || el.id || el.tagName, obscured: !el.contains(hit),
              overflow: document.documentElement.scrollWidth > innerWidth};
    });
    if (info.obscured || info.overflow) failures.push(JSON.stringify(info));
    return info.target;
  }
  async function focus(name) {
    for (let i = 0; i < 36; ++i) {
      await page.keyboard.press("Tab");
      const focused = await page.evaluate(() => document.activeElement.tagName);
      if (focused === "BODY") continue;
      const current = await visible();
      if (current === name) return;
      if (current === "SUMMARY" && await page.evaluate(() => !document.activeElement.parentElement.open)) {
        await page.keyboard.press("Enter");
      }
    }
    throw Error("No keyboard route to " + name);
  }
  async function act(name, expected) {
    await focus(name);
    const before = await page.locator("#status").textContent();
    await page.keyboard.press("Enter");
    await page.waitForFunction(old => document.getElementById("status").textContent !== old,
                               before, {timeout: 2500});
    assert.match(await page.locator("#status").textContent(), expected);
    assert.equal(await visible(), name);
  }
  await act("preview", /3 available/);
  await act("cancel", /3 available/);
  await act("preview", /3 available/);
  await act("confirm", /2 available/);
  await act("confirm", /No stock change/);
  await act("shortcut", /FAIL/);
  await act("invite", /Ready/);
  assert.match(await page.locator("#guidance").textContent(), /Interrupt keeps/);
  assert.equal(await page.locator("#turnActions .primary").getAttribute("data-act"), "release");
  await act("release", /Released/);
  assert.match(await page.locator("#guidance").textContent(), /saw this question/);
  assert.equal(await page.locator("#turnActions .primary").getAttribute("data-act"), "reply");
  await act("reply", /Admitted/);
  assert.equal(await page.locator("button.primary[data-act=question]").count(), 1);
  await act("question", /Would/);
  await act("release", /Released/);
  await act("reply", /too early/);
  await act("forge", /denied/);
  await act("record", /Human decision/);
  await act("share", /A → B → A/);
  assert.match(await page.locator("#data").textContent(), /basis/);
  await act("withdraw", /withheld, withheld/);
  await act("reset", /New exercise/);
  await act("invite", /Ready/);
  await act("release", /Released/);
  await act("stale", /failed/);
  await act("pause", /Prior exposure released/);
  assert.match(await page.locator("#guidance").textContent(), /already saw.*cannot take it back.*closed to replies/);
  await focus("direction");
  await page.keyboard.press("ArrowDown");
  await act("redirect", /Explain how to cancel/);
  await page.reload({waitUntil: "networkidle"});
  assert.ok(await page.locator('input[value="cancel"]').isChecked());
  await act("late", /Refused/);
  await act("object", /protected/);
  await act("redirect", /Holds preserved/);
  await act("record", /held/);
  await act("unsafe", /withheld/);
  await act("share", /contested/);
  await act("review", /verified/);
  await act("record", /Human decision/);
  await act("reset", /New exercise/);
  await act("invite", /Ready/);
  await act("pause", /exposure none/);
  assert.match(await page.locator("#guidance").textContent(), /No question was shared.*closed to replies/);
  await act("release", /Refused/);
  await act("reset", /New exercise/);
  await page.close();
  assert.deepEqual([...new Set(failures)], []);
  console.log("PASS", width, "px, keyboard, focus, layout, named controls, polite live region");
}

async function tour(browser, url, width) {
  const page = await browser.newPage({viewport: {width, height: 800}, javaScriptEnabled: false});
  const unexpected = [];
  page.on("request", r => {
    if (r.url().split("#")[0] !== url.href) unexpected.push(r.url());
  });
  await page.goto(url.href);
  if (process.env.CAPTURE_DIR) {
    await page.screenshot({path: process.env.CAPTURE_DIR + "/tour-" + width + ".png", fullPage: true});
  }
  const seen = new Set(["start"]);
  for (const id of seen) {
    await page.goto(url.href + "#" + id);
    const visible = page.locator("article:visible");
    assert.equal(await visible.count(), 1);
    assert.equal(await visible.getAttribute("id"), id);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    for (const a of await visible.locator("a").all()) {
      const target = await a.getAttribute("href");
      assert.match(target, /^#[a-z-]+$/);
      seen.add(target.slice(1));
    }
    if (id !== "start") {
      await visible.locator("summary").press("Enter");
      assert.ok(await visible.locator("li").count());
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    }
  }
  assert.equal(seen.size, await page.locator("article").count());
  await page.goto(url.href + "#start");
  for (const id of ["look","invite","sent","reply","test","change","choice","hold","review","start"]) {
    await page.keyboard.press("Tab");
    assert.equal(await page.locator(":focus").getAttribute("href"), "#" + id);
    await page.keyboard.press("Enter");
    await page.locator("#" + id).waitFor({state:"visible",timeout:2000});
    assert.equal(await page.locator(":focus").getAttribute("id"), id);
  }
  assert.deepEqual(unexpected, []);
  await page.close();
  console.log("PASS", width, "px, static replay,", seen.size, "scenes, keyboard and no subrequests");
}

(async () => {
  const url = process.argv[2] ? new URL(process.argv[2]) : null;
  if (url) assert.equal(url.hostname, "127.0.0.1");
  const file = require("node:url").pathToFileURL(require("node:path").join(__dirname, "Bicycle.html"));
  const browser = await chromium.launch({headless: true});
  try {
    console.log("Chromium", browser.version());
    for (const width of [1280, 320]) {
      await tour(browser, file, width);
      if (url) await walk(browser, url, width);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
