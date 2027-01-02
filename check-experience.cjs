// Firefox exercise of the local Workspace against fictional deployment responses.
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const { once } = require("node:events");
const { createInterface } = require("node:readline");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { firefox } = require(process.env.ODGI_CHROME ? "playwright-core" : "playwright");

const home = fs.mkdtempSync(path.join(os.tmpdir(), "experience-"));
const workspace = path.join(home, ".odgi-workspace");
const mode = (value) => fs.writeFileSync(path.join(home, "fixture-mode"), value);
const old = "a".repeat(40);
let server, browser, context, page;
const errors = [];
const act = (name) => page.locator(`[data-act="${name}"]:visible`).first().click();
const access = (role) => page.locator(`[data-access="${role}"]`);
const visible = (scope, text) => scope.getByText(text, { exact: true }).waitFor();
const refresh = () => act("experienceRefresh");
const link = (role, name) => access(role).getByRole("link", { name });
const state = () => JSON.parse(fs.readFileSync(path.join(workspace, "workspace.json")));
const field = (key) => page.locator("#experience-" + key);

async function waitForLink(role, name, expected) {
  await page.waitForFunction(
    ([role, name, url]) => [...document.querySelectorAll(`[data-access="${role}"] a`)]
      .some((el) => el.getAttribute("aria-label").startsWith(name + " (") && el.getAttribute("href") === url),
    [role, name, expected],
  );
}

async function open() {
  server = spawn("python3", ["-B", "test_experience.py", "--serve-fixture"], {
    env: { HOME: home, PATH: process.env.PATH },
    stdio: ["ignore", "pipe", "inherit"],
  });
  const [url] = await once(createInterface({ input: server.stdout }), "line");
  context = await browser.newContext({ viewport: { width: 1360, height: 850 } });
  await context.route(/^https:\/\/(?:dpl-old\.vercel\.app|second\.example)\//, (route) => {
    assert.equal(route.request().headers().referer, undefined);
    const restricted = new URL(route.request().url()).hostname === "dpl-old.vercel.app";
    return route.fulfill({
      status: restricted ? 401 : 200,
      contentType: "text/html",
      body: restricted ? "<h1>Acceso del proveedor</h1>" : "<h1>Otro caso</h1>",
    });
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
  return state().active;
}

async function settings() {
  await act("experienceEdit");
  await page.getByRole("dialog").waitFor();
}

async function run() {
  browser = await firefox.launch({ executablePath: process.env.ODGI_CHROME });
  console.log("Firefox " + browser.version() + " · datos sintéticos");
  await open();
  await create("Garden", true);
  await settings();
  await field("base").fill("https://garden.example");
  await act(await page.getByRole("button", { name: "Guardar", exact: true }).getAttribute("data-act"));

  const [product, first] = await create("Lectura");
  await visible(access("preview"), "Todavía no hay una vista previa vinculada.");
  await page.getByRole("button", { name: "Vincular vista previa" }).click();
  await field("path").fill("/work/reading");
  await page.getByRole("button", { name: "Guardar enlaces", exact: true }).click();
  await waitForLink("production", "Producción", "https://garden.example/work/reading");
  assert.equal(await access("preview").getByRole("link").count(), 0);

  const grant = { repo: "example/garden", project: "prj_garden", team: "team_example",
    previewBranch: "case/reading", stagingBranch: "staging", pull: 3, restricted: ["preview"] };
  const grants = path.join(workspace, "experience-grants.json");
  fs.writeFileSync(grants, JSON.stringify({ [product]: { [first]: grant } }), { mode: 0o600 });
  await refresh();
  await visible(access("preview"), "Despliegue fallido");
  await visible(access("production"), "Merge sin despliegue verificado");
  await waitForLink("production", "Último despliegue disponible", "https://dpl-live.vercel.app/work/reading");
  await waitForLink("preview", "Vista previa", "https://dpl-old.vercel.app/work/reading");
  await waitForLink("staging", "Staging", "https://dpl-stage.vercel.app/work/reading");
  await waitForLink("pull", "PR", "https://github.com/example/garden/pull/3");
  await waitForLink("repository", "Repositorio", "https://github.com/example/garden");
  assert.match(await access("preview").innerText(), /Acceso restringido/);
  if (process.env.CAPTURE_DIR) {
    await page.waitForFunction(() => !document.querySelector("#notice").textContent, null, { timeout: 9000 });
    await page.screenshot({ path: path.join(process.env.CAPTURE_DIR, "experience-firefox.png") });
  }
  console.log("✓ Vista ausente, producción heredada, despliegue fallido y merge sin despliegue");

  const idea = page.locator("#idea");
  for (let n = 0; n < 5; n++) {
    await idea.fill(("Observación de lectura " + n + ". ").repeat(125));
    await act("send");
    await page.waitForFunction((count) => document.querySelectorAll(".mine").length === count
      && !document.querySelector("#idea").readOnly, n + 1);
  }
  const draft = "Pregunta por retomar.\n" + "Una observación provisional.\n".repeat(42);
  await idea.fill(draft);
  const positions = await page.evaluate(async () => {
    const field = document.querySelector("#idea");
    const history = document.querySelector("#history");
    field.setSelectionRange(240, 257, "backward");
    field.scrollTop = 125;
    history.scrollTop = 145;
    await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
    field.dispatchEvent(new Event("select"));
    return [field.selectionStart, field.selectionEnd, field.selectionDirection, field.scrollTop, history.scrollTop];
  });
  assert.ok(positions[3] > 0 && positions[4] > 0);
  const preview = link("preview", /Vista previa/);
  assert.equal(await preview.getAttribute("rel"), "noopener noreferrer");
  const [opened] = await Promise.all([context.waitForEvent("page"), preview.click()]);
  await opened.getByRole("heading", { name: "Acceso del proveedor" }).waitFor();
  assert.equal(await opened.evaluate(() => window.opener), null);
  await opened.close();
  await page.bringToFront();
  assert.equal(await idea.inputValue(), draft);
  assert.deepEqual(await page.evaluate(() => {
    const f = document.querySelector("#idea");
    return [f.selectionStart, f.selectionEnd, f.selectionDirection, f.scrollTop, document.querySelector("#history").scrollTop];
  }), positions);
  await visible(page, "Guardado");
  console.log("✓ Abrió en otra pestaña sin referrer ni opener y conservó texto, selección y desplazamientos");

  await access("preview").getByRole("button", { name: "Registrar revisión de Vista previa" }).click();
  await visible(page.getByRole("dialog"), old);
  await page.getByRole("button", { name: "Registrar revisión", exact: true }).click();
  await page.getByRole("button", { name: "Revisiones evaluadas" }).waitFor();
  mode("pending");
  await refresh();
  await visible(access("preview"), "Despliegue pendiente");
  mode("restricted");
  await refresh();
  await visible(access("preview"), "Acceso restringido");
  assert.equal(await access("preview").getByRole("link").count(), 0);
  mode("promoted");
  await refresh();
  await waitForLink("preview", "Vista previa", "https://dpl-next.vercel.app/work/reading");
  await page.getByRole("button", { name: "Revisiones evaluadas" }).click();
  const history = page.getByRole("dialog");
  await visible(history, old);
  assert.equal(await history.getByRole("link").getAttribute("href"), "https://dpl-old.vercel.app/work/reading");
  await act("close");
  console.log("✓ Pendiente, acceso restringido y revisión histórica tras un despliegue nuevo");

  const [, second] = await create("Segundo caso");
  await settings();
  await field("preview").fill("https://second.example/work");
  await field("preview-revision").fill("manual-b");
  await page.getByRole("button", { name: "Guardar enlaces", exact: true }).click();
  await waitForLink("preview", "Vista previa", "https://second.example/work");
  assert.equal(await page.getByRole("button", { name: "Revisiones evaluadas" }).count(), 0);
  await act("switch:" + first);
  await waitForLink("preview", "Vista previa", "https://dpl-next.vercel.app/work/reading");
  assert.equal(await idea.inputValue(), draft);
  assert.deepEqual(await idea.evaluate((f) => [f.selectionStart, f.selectionEnd, f.selectionDirection]), positions.slice(0, 3));
  await act("switch:" + second);
  await waitForLink("preview", "Vista previa", "https://second.example/work");

  await stop();
  await open();
  const resumed = page.locator("#idea");
  await waitForLink("preview", "Vista previa", "https://second.example/work");
  await act("switch:" + first);
  await waitForLink("preview", "Vista previa", "https://dpl-next.vercel.app/work/reading");
  assert.equal(await resumed.inputValue(), draft);
  assert.deepEqual(await resumed.evaluate((f) => [f.selectionStart, f.selectionEnd, f.selectionDirection, f.scrollTop]), positions.slice(0, 4));
  await page.getByRole("button", { name: "Revisiones evaluadas" }).click();
  await visible(page.getByRole("dialog"), old);
  await act("close");
  fs.writeFileSync(grants, "{}");
  await refresh();
  await visible(access("preview"), "Todavía no hay una vista previa vinculada.");
  assert.equal(await page.getByRole("button", { name: "Revisiones evaluadas" }).count(), 0);
  const openedContext = await page.evaluate(() => api("open"));
  assert.equal(openedContext.work.experienceHistory, undefined);
  assert.equal(openedContext.work.experience, undefined);
  await act("switch:" + second);
  await waitForLink("preview", "Vista previa", "https://second.example/work");
  assert.deepEqual(errors, []);
  console.log("✓ Aislamiento por iniciativa, persistencia tras reiniciar y retirada de la autorización");
}

run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
}).finally(async () => {
  if (server) await stop();
  if (browser) await browser.close();
  fs.rmSync(home, { recursive: true, force: true });
});
