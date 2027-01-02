// Exercise the installed host in a disposable account. No user profile or server needed.
const assert = require("node:assert/strict");
const { spawn, execFileSync } = require("node:child_process");
const { createInterface } = require("node:readline");
const { once } = require("node:events");
const fs = require("node:fs"),
  os = require("node:os"),
  path = require("node:path");
const { chromium, firefox } = require(process.env.ODGI_CHROME ? "playwright-core" : "playwright");
const home = fs.mkdtempSync(path.join(os.tmpdir(), "initiative-"));
const app = path.join(home, "odgi"),
  folder = path.join(home, "garden");
const env = { HOME: home, PATH: process.env.PATH };
fs.mkdirSync(folder);
fs.writeFileSync(path.join(folder, "Guide.md"), "Protect quiet reading.");
execFileSync("python3", ["-B", "install.py", app]);
const roadmap = path.join(folder, "ROADMAP.md");
fs.writeFileSync(roadmap, "## Rain garden\nObjective: Keep water.\nPending: Test drainage.");
const native = path.join(home, "native");
fs.mkdirSync(native);
const cli = (args, input) =>
  execFileSync(app, args, { cwd: native, env, input, stdio: ["pipe", "pipe", "pipe"] });
cli(["create", "catalog"]);
cli(["dgf", "init", "product", "Catalog"]);
cli(
  ["dgf", "put"],
  JSON.stringify({
    id: "scan",
    layer: "principles",
    fields: { intent: "Scan clearly", affected: "Visitors", tradeoff: "Less detail" },
  }),
);
let server, browser, p;
const errors = [];
async function launch() {
  server = spawn(app, ["workspace", "--port", "0", "--allow", folder, "--allow", native], {
    env,
    stdio: ["ignore", "pipe", "inherit"],
  });
  const [url] = await once(createInterface({ input: server.stdout }), "line");
  p = await browser.newPage({ viewport: { width: 1340, height: 780 } });
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("response", (r) => {
    if (r.status() >= 400) errors.push(r.status());
  });
  p.setDefaultTimeout(4500);
  await p.goto(url);
}
async function stop() {
  await p.close();
  const done = once(server, "exit");
  server.kill();
  await done;
}
const click = (a) =>
  p
    .locator('[data-act="' + a + '"]:visible')
    .first()
    .click();
const see = (t) => p.getByText(t, { exact: true }).first().waitFor();
const val = () => p.locator("#idea").inputValue();
async function run() {
  browser = await (process.env.FIREFOX ? firefox : chromium).launch({
    executablePath: process.env.ODGI_CHROME,
  });
  await launch();
  await click("new");
  await p.fill("#name", "Harbor");
  await click("add");
  await p.locator("h1").filter({ hasText: "Harbor" }).waitFor();
  assert.equal(await p.inputValue("#model"), "native");
  await p.selectOption("#model", "auto");
  const autoHelp = p.getByRole("button", { name: "Acerca de Automático" });
  await autoHelp.focus();
  const tooltip = p.getByRole("tooltip");
  await tooltip.waitFor();
  assert.equal(await p.locator("#model").getAttribute("aria-describedby"), "autoTooltip");
  assert.equal(await tooltip.textContent(),
    "DGF selecciona el modelo adecuado para tu tarea, respetando tus preferencias de privacidad y consumo");
  await autoHelp.press("Escape");
  await tooltip.waitFor({ state: "hidden" });
  await click("settings");
  await click("intelligence");
  await see("Inteligencia nativa");
  await click("provider:chatgpt");
  await see("Continue with ChatGPT");
  assert.equal(await p.locator("#providerKey").count(), 0);
  await see("Administrar uso");
  await click("intelligence");
  await click("provider:openai");
  await see("Conectar");
  assert.equal(await p.locator("#providerKey").getAttribute("type"), "password");
  await p.fill("#providerKey", "bad");
  await click("connect:openai");
  await p.locator("#providerStatus").filter({ hasText: "Formato de clave inválido" }).waitFor();
  assert.equal(await p.inputValue("#providerKey"), "");
  await click("intelligence");
  await click("favorites");
  await see("Verifica un proveedor para añadir sus modelos.");
  await click("intelligence");
  await click("prefs:product");
  assert.equal(await p.inputValue("#billing"), "chatgpt");
  await p.selectOption("#defaultMode", "local");
  await click("savePrefs:product");
  await see("Preferencias guardadas.");
  await click("rememberPref");
  await p.fill("#preference", "Keep notes here");
  await click("remember");
  await p
    .getByText(/Keep notes here/)
    .first()
    .waitFor();
  await click("close");
  const emptyDrafts = [];
  const watchDraft = (r) => {
    if (r.method() !== "POST") return;
    const q = r.postDataJSON();
    if (q.action === "draft" && q.slot === "idea" && !q.text) emptyDrafts.push(q.version);
  };
  p.on("request", watchDraft);
  await p.fill("#idea", "Recuerda mis preferencias");
  await click("send");
  await p.locator("article summary", { hasText: "Inteligencia nativa · Local" }).click();
  await p.locator("article").filter({ hasText: "Keep notes here" }).waitFor();
  assert.equal(await p.inputValue("#model"), "local");
  await click("settings");
  await click("close");
  p.off("request", watchDraft);
  assert.deepEqual(emptyDrafts, [], "An empty caret must not change the reviewed message version");
  await p.fill("#idea", "private harbor");
  await click("new");
  await p.fill("#name", "Garden");
  await p.selectOption("#folder", "0");
  await p.check("#found input[value='Guide.md']");
  await p.check('#found input[value="ROADMAP.md"]');
  await click("add");
  await p.locator("h1").filter({ hasText: "Garden" }).waitFor();
  assert.equal(await val(), "");
  await click("start");
  await p.fill("#name", "Paths");
  await p.selectOption("#type", "Case Study");
  await p.fill("#intent", "Connect the paths.");
  await p.setInputFiles("#file", { name: "map.txt", mimeType: "text/plain", buffer: Buffer.from("A map") });
  await click("begin");
  await see("Connect the paths.");
  await click("govern");
  await click("pin:0");
  await see("Protect quiet reading.");
  await click("close");
  await click("brief");
  await click("field:audience");
  await p.fill("#value", "Readers");
  await click("update:audience");
  await see("Readers");
  await click("close");
  await click("context");
  await p.locator("dialog [data-context]").first().selectOption("local");
  await click("insert");
  assert.equal(await val(), "");
  assert.equal(await p.textContent("#contextCount"), "1");
  await p.fill("#idea", "First question");
  await p.press("#idea", "Control+Enter");
  await see("First question");
  await click("use:0");
  await p.selectOption("#destination", "decisions");
  await click("append");
  await p.locator("dialog").getByText("First question", { exact: true }).waitFor();
  await click("close");
  await click("create");
  await p.fill("#name", "Chapter");
  await p.fill("#body", "First edition");
  await click("make");
  await p.locator("aside button").filter({ hasText: "Chapter" }).click();
  await click("edit");
  await p.fill("#editor", "New edition");
  await click("save");
  await see("New edition");
  await click("back");
  const draft = "Return to these words";
  await p.fill("#idea", draft);
  await p.press("#idea", "Shift+ArrowLeft");
  await p.press("#idea", "Shift+ArrowLeft");
  await p.locator("aside button").filter({ hasText: "Chapter" }).click();
  await click("compare");
  await see("First edition");
  await p.locator(".copy").last().selectText();
  await click("annotate");
  await p.fill("#note", "Question about this");
  await click("note");
  await see("Question about this");
  await click("back");
  assert.equal(await val(), draft);
  assert.deepEqual(
    await p
      .locator("#idea")
      .evaluate((f) => [document.activeElement === f, f.selectionStart, f.selectionEnd]),
    [true, draft.length - 2, draft.length],
  );
  await p.locator("[data-size=nav]").press("ArrowRight");
  await click("settings");
  await p.selectOption("#mode", "full");
  await p.selectOption("#order", "nav side talk");
  await click("apply");
  await p.locator("aside button").filter({ hasText: "Chapter" }).click();
  assert.equal(await p.locator("#talk").isVisible(), false);
  await p.keyboard.press("Escape");
  await p.locator("#idea").waitFor();
  await click("start");
  await p.fill("#name", "Pond");
  await click("begin");
  await p.locator("h1").filter({ hasText: "Pond" }).waitFor();
  assert.equal(await val(), "");
  await p.selectOption("#product", { label: "Harbor" });
  await p.locator("h1").filter({ hasText: "Harbor" }).waitFor();
  assert.equal(await val(), "private harbor");
  assert.equal(await p.inputValue("#model"), "local");
  await p.selectOption("#product", { label: "Garden" });
  await p.locator("nav button").filter({ hasText: "Paths" }).click();
  await p.locator("h1").filter({ hasText: "Paths" }).waitFor();
  assert.equal(await val(), draft);
  await stop();
  await launch();
  await p.locator("h1").filter({ hasText: "Paths" }).waitFor();
  assert.equal(await val(), draft);
  await see("First question");
  await click("settings");
  await p.selectOption("#mode", "split");
  await click("apply");
  await p.locator("aside button").filter({ hasText: "Chapter" }).click();
  await see("Question about this");
  assert(await p.isVisible("#idea"));
  await click("back");
  for (const width of [1024, 720, 390, 320]) {
    await p.setViewportSize({ width, height: 710 });
    await p.waitForFunction(() => document.documentElement.scrollWidth <= innerWidth);
  }
  await click("toggle:side");
  await p.locator("aside button").filter({ hasText: "Chapter" }).click();
  await click("compare");
  await see("First edition");
  await click("back");
  assert.equal(await val(), draft);
  await p.setViewportSize({ width: 1280, height: 760 });
  await click("suggest");
  await click("candidate:0");
  await click("resolve:0:later");
  await click("candidate:0");
  await p.fill("#initialStatus", "Observing");
  await click("resolve:0:create");
  await p.locator("h1").filter({ hasText: "Rain garden" }).waitFor();
  fs.appendFileSync(roadmap, "\nDecision: Keep the trees.");
  await click("suggest");
  await click("rescan");
  await click("candidate:0");
  await click("resolve:0:refresh");
  await p.locator("aside button").filter({ hasText: "Recuperación · Rain garden" }).click();
  await click("compare");
  assert.equal(await p.locator(".copy").count(), 2);
  assert.match(await p.innerText("aside"), /Keep the trees/);
  await click("back");
  await p.locator("nav button").filter({ hasText: "Paths" }).click();
  await p.locator("h1").filter({ hasText: "Paths" }).waitFor();
  assert.equal(await val(), draft);
  await click("new");
  await p.fill("#name", "Catalog");
  await p.selectOption("#folder", "1");
  await see("Se recuperará el Product DGF local.");
  await click("add");
  await p.locator("h1").filter({ hasText: "Catalog" }).waitFor();
  await click("govern");
  await click("pin:0");
  assert.match(await p.innerText("dialog pre"), /Scan clearly/);
  await stop();
  assert.deepEqual(errors, []);
  console.log("Installed Workspace browser checks passed");
}
run()
  .catch(async (e) => {
    console.error(e, errors);
    if (p && !p.isClosed()) console.error((await p.locator("body").innerText()).slice(-750));
    process.exitCode = 1;
  })
  .finally(async () => {
    if (server && !server.killed) server.kill();
    await browser?.close();
    fs.rmSync(home, { recursive: true, force: true });
  });
