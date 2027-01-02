// Firefox coverage of the provider handoff using isolated, fictional accounts.
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const { createInterface } = require("node:readline");
const { once } = require("node:events");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { firefox } = require(process.env.ODGI_CHROME ? "playwright-core" : "playwright");
const home = fs.mkdtempSync(path.join(os.tmpdir(), "odgi-onboarding-"));
let server, browser, context, page, origin;
const errors = [];
const act = (id) => page.locator(`[data-act="${id}"]:visible`).first().click();
const see = (text) => page.getByText(text, { exact: true }).first().waitFor();
const settings = async () => { await act("settings"); await act("services"); };

async function launch() {
  server = spawn("python3", ["-B", "test_service_links.py", "--serve-fixture"], {
    env: { HOME: home, PATH: process.env.PATH },
    stdio: ["ignore", "pipe", "inherit"],
  });
  const [url] = await once(createInterface({ input: server.stdout }), "line");
  origin = new URL(url).origin;
  context = await browser.newContext({ viewport: { width: 1360, height: 850 } });
  await context.route(/^https:\/\/(github\.com|vercel\.com)\//, (route) => {
    const req = route.request();
    const attempt = new URL(req.url());
    const state = attempt.searchParams.get("state");
    assert.ok(state);
    const github = attempt.hostname === "github.com";
    const registration = attempt.pathname === "/settings/apps/new";
    if (registration) {
      assert.equal(req.method(), "POST");
      const manifest = JSON.parse(new URLSearchParams(req.postData()).get("manifest"));
      assert.deepEqual(manifest.default_permissions,
        { contents: "read", pull_requests: "read", metadata: "read" });
      assert.equal(manifest.public, false);
    } else if (github) {
      assert.equal(attempt.searchParams.get("code_challenge_method"), "S256");
    }
    const callback = registration ? "/services/github/registered" :
      github ? "/services/github/callback" : "/services/vercel/callback";
    return route.fulfill({ status: 302, headers: {
      location: origin + callback + "?" + new URLSearchParams({ state, code: "fictional-callback-code" }),
    } });
  });
  page = await context.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  page.setDefaultTimeout(6000);
  await page.goto(url);
}

async function stop() {
  await context.close();
  const done = once(server, "exit");
  server.kill();
  await done;
  server = null;
}

async function create(name, product = false) {
  await act(product ? "new" : "start");
  await page.locator("#name").fill(name);
  await act(product ? "add" : "begin");
  await page.getByRole("heading", { name, exact: true }).waitFor();
}

async function handoff(name, register = false) {
  const [tab] = await Promise.all([context.waitForEvent("page"), page.getByRole("link", { name }).click()]);
  tab.on("pageerror", (e) => errors.push(e.message));
  if (register) await tab.getByRole("button", { name: "Registrar la aplicación en GitHub" }).click();
  await tab.getByRole("dialog").getByText(register ? "Aplicación registrada. Instálala en los repositorios que quieras consultar." :
    "Cuenta conectada", { exact: true }).first().waitFor({ timeout: 12000 });
  await tab.close();
}

async function run() {
  browser = await firefox.launch({ executablePath: process.env.ODGI_CHROME });
  await launch();
  await create("Garden", true);
  await settings();
  await act("serviceOpen:github");
  await handoff(/Continuar en GitHub/, true);
  await act("services");
  await page.getByRole("link", { name: /Elegir repositorios en GitHub/ }).waitFor();
  await act("serviceOpen:github");
  await handoff(/Continuar en GitHub/);
  await act("services");
  await act("serviceList:github");
  await page.locator("#service-resource").selectOption("101");
  await act("serviceBind:github");
  await see("Vinculado · example/garden");
  await act("serviceOpen:vercel");
  await page.locator("#service-slug").fill("fictional-vercel");
  await page.locator("#service-client").fill("oac_fictional");
  await page.locator("#service-secret").fill("fictional-vercel-secret");
  await page.locator("#service-confirmed").check();
  await act("serviceStartVercel");
  await handoff(/Continuar en Vercel/);
  await act("services");
  await act("serviceList:vercel");
  await page.locator("#service-resource option[value=prj_garden]").waitFor({ state: "attached" });
  assert.equal(await page.locator("#service-resource option").count(), 2);
  await page.locator("#service-resource").selectOption("prj_garden");
  await act("serviceBind:vercel");
  await see("Vinculado · garden");
  await act("close");

  await create("Primera iniciativa");
  await settings();
  assert.equal(await page.getByText("Vinculado · example/garden").count(), 0);
  await act("serviceList:github");
  await page.locator("#service-previewBranch").selectOption("case/read");
  await page.locator("#service-pull").selectOption("11");
  await act("serviceBind:github");
  await see("Vinculado · example/garden");
  await act("serviceList:vercel");
  await page.locator("#service-previewBranch").selectOption("case/read");
  await act("serviceBind:vercel");
  await see("Vinculado · garden");
  await act("close");
  await act("experienceEdit");
  await page.locator("#experience-path").fill("/work/reading");
  await page.getByRole("button", { name: "Guardar enlaces", exact: true }).click();
  const preview = page.getByRole("link", { name: /Vista previa/ });
  await preview.waitFor();
  assert.equal(await preview.getAttribute("href"), "https://garden-case.vercel.app/work/reading");
  if (process.env.CAPTURE_DIR) {
    await page.waitForFunction(() => !document.querySelector("#notice").textContent, null, { timeout: 9000 });
    await settings();
    await see("Vinculado · garden");
    await page.screenshot({ path: path.join(process.env.CAPTURE_DIR, "services-firefox.png") });
    await act("close");
  }
  await create("Segunda iniciativa");
  await see("Todavía no hay una vista previa vinculada.");
  assert.equal(await preview.count(), 0);
  const first = page.getByRole("button", { name: "Primera iniciativa", exact: true });
  await first.click();
  await preview.waitFor();
  await stop();
  await launch();
  await page.getByRole("link", { name: /Vista previa/ }).waitFor();
  await settings();
  await see("Vinculado · garden");
  await act("serviceConfirmRevoke:vercel");
  await act("serviceRevoke:vercel");
  await see("Sin conectar");
  await act("close");
  await page.getByRole("link", { name: /Vista previa/ }).waitFor({ state: "hidden" });
  const workspace = fs.readFileSync(path.join(home, ".odgi-workspace", "workspace.json"), "utf8");
  assert.doesNotMatch(workspace, /ghu_|fictional-vercel-secret|NeverUseThisExchangeToken/);
  assert.deepEqual(errors, []);
  console.log("Firefox · conexión, permisos, selección, aislamiento, persistencia y revocación verificados");
}

run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
}).finally(async () => {
  if (server) await stop();
  if (browser) await browser.close();
  fs.rmSync(home, { recursive: true, force: true });
});
