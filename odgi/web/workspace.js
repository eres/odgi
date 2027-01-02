"use strict";
const $ = (selector) => document.querySelector(selector);
const all = (selector) => [...document.querySelectorAll(selector)];
const esc = (text) =>
  String(text ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const paths = {
  panel: "M4 3h16q2 0 2 2v14q0 2-2 2H4q-2 0-2-2V5q0-2 2-2M9 3v18",
  layers: "m2 8 10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5",
  down: "m6 9 6 6 6-6",
  up: "m6 15 6-6 6 6",
  right: "m9 5 7 7-7 7",
  arrow: "M12 20V4m-7 7 7-7 7 7",
  back: "M20 12H4m7-7-7 7 7 7",
  plus: "M12 4v16M4 12h16",
  close: "m6 6 12 12M6 18 18 6",
  book: "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  file: "M5 2h9l5 5v15H5zM14 2v6h5M9 12h6M9 16h5",
  chat: "M21 11a9 9 0 0 1-13 8l-6 2 2-6a9 9 0 1 1 17-4Z",
  activity: "M2 12h5l4-9 4 18 3-9h4",
  settings: "M3 7h4m4 0h10M3 17h11m4 0h3M11 7a2 2 0 1 1-4 0 2 2 0 0 1 4 0M18 17a2 2 0 1 1-4 0 2 2 0 0 1 4 0",
  mic: "M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0zM5 10v2a7 7 0 0 0 14 0v-2M12 19v3",
  clip: "m21 11-9 9A6 6 0 0 1 3.5 11.5l9-9a4 4 0 0 1 5.6 5.6L9 17.2a2 2 0 0 1-2.8-2.8l8-8",
  compare: "M10 4H3v16h7zM14 4h7v16h-7z",
  note: "M4 20l5-1L21 7l-4-4L5 15zM14 6l4 4",
  memory: "M3 10a9 9 0 1 1 2 8M3 4v6h6M12 7v6l3 2",
  update: "M20 10a8 8 0 0 0-15-2l-2 3m0-6v6h6M4 14a8 8 0 0 0 15 2l2-3m0 6v-6h-6",
  check: "m4 12 5 5L20 6",
  expand: "M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6",
  tree: "M4 3v15h6M4 7h6m1-3h9v6h-9zm0 11h9v6h-9z",
  export: "M12 2v13m-5-5 5 5 5-5M3 15v6h18v-6",
};
const icon = (name) =>
  name ? `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name]}"/></svg>` : "";
const btn = (action, label, glyph = "", cls = "", title = "") =>
  `<button data-act="${esc(action)}" class="${cls}" ${title ? `aria-label="${esc(title)}" title="${esc(title)}"` : ""}>${icon(glyph)}${label}</button>`;
const tool = (a, label, glyph, cls = "") => btn(a, "", glyph, "tool " + cls, label);
const logo = `<svg class="logo" viewBox="0 0 32 32" aria-hidden="true"><path fill="currentColor" d="M2 16A14 14 0 0 1 16 2v14L2 30zM30 16a14 14 0 0 1-14 14V16L30 2z"/><path fill="currentColor" d="M2 16h14V2zM16 30l14-14H16z"/></svg>`;
let data,
  work,
  layout,
  review,
  pane = "talk",
  timer,
  queue = Promise.resolve(),
  actions = Promise.resolve();
const dialog = $("dialog"),
  narrow = matchMedia("(max-width: 880px)");
const scope = () => data.at[1],
  brief = () => work.briefs.at(-1);
const defaults = () => ({ nav: 244, side: 320, mode: "expand", order: "nav talk side" });
const date = (x) => new Date(x).toLocaleDateString("es", { day: "numeric", month: "short" });
const paragraph = (t) => "<p>" + esc(t) + "</p>";
const row = (a, t, i = "file", cls = "") => btn(a, esc(t), i, "row " + cls);
const option = (id, t, on) =>
  '<option value="' + esc(id) + '" ' + (on ? "selected" : "") + ">" + esc(t) + "</option>";
const options = (map, selected) =>
  Object.entries(map)
    .map(([k, v]) => option(k, v, k === selected))
    .join("");
const heading = (t) => "<h3>" + esc(t) + "</h3>";
const roles = {
  native: "ODGI",
  recovery: "Recuperación local",
  human: "Tú",
  proposal: "Propuesta editorial",
  model: "Sugerencia del modelo",
};
const allArtifacts = () =>
  Object.entries(work.artifacts).sort(
    ([a], [b]) => work.updates.findIndex((u) => u.id === a) - work.updates.findIndex((u) => u.id === b),
  );
const labels = {
  intent: "Intención",
  audience: "Audiencia",
  scope: "Alcance",
  requirements: "Requisitos específicos",
  decisions: "Decisiones de diseño",
  exceptions: "Excepciones propuestas",
  acceptance: "Criterios de aceptación",
  evaluation: "Evaluación",
  learning: "Aprendizaje candidato",
  humanApproval: "Revisión humana",
  status: "Estado",
};
function feedback(t) {
  $("#notice").textContent = t;
  clearTimeout(timer);
  timer = setTimeout(() => ($("#notice").textContent = ""), 6500);
  if (dialog.open) $("#warning").textContent = t;
}
async function api(action, args = {}) {
  if (["voice", "interaction"].includes(action) && !data?.speech) throw Error("Dictado no configurado");
  const res = await fetch("/api", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Workspace": "1" },
    body: JSON.stringify({ action, at: data?.at, version: work?.version, ...args }),
  });
  const result = await res.json();
  if (!res.ok) throw Error(result.error || "No se pudo guardar. Conserva una copia.");
  return result;
}
function modal(title, html) {
  dialog.innerHTML =
    '<div class="line"><h2 id="title">' +
    esc(title) +
    "</h2>" +
    tool("close", "Cerrar", "close") +
    '</div><div id="warning" role="alert"></div>' +
    html;
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
  (dialog.querySelector("[autofocus]") || dialog.querySelector("button")).focus();
}
function record(field) {
  const d = {
    text: field.value,
    view: [
      field.selectionStart,
      field.selectionEnd,
      Math.max(0, Math.round(field.scrollTop)),
      field.selectionDirection || "none",
    ],
  };
  if (field === document.activeElement || !field.saved || d.text !== field.saved.text) field.saved = d;
  return field.saved;
}
function restore(field, d, focus = true) {
  if (!field) return;
  field.value = d?.text || "";
  if (focus) field.focus({ preventScroll: true });
  if (d?.view) {
    const [a, b, scroll, dir] = d.view;
    field.setSelectionRange(a, b, dir);
    field.scrollTop = scroll;
  }
  field.saved = d;
}
let dirty = false;
function bind(field, slot, d, focus) {
  field.dataset.slot = slot;
  restore(field, d, focus);
  function changed() {
    if (!field.isConnected || (field !== document.activeElement && field.value === field.saved?.text)) return;
    record(field);
    dirty = true;
    clearTimeout(field.debounce);
    field.debounce = setTimeout(() => persist(field).catch((e) => feedback(e.message)), 260);
  }
  for (const evt of ["input", "select", "keyup", "mouseup", "scroll"]) field.addEventListener(evt, changed);
}
function persist(field) {
  if (!field?.isConnected) return;
  clearTimeout(field.debounce);
  const slot = field.dataset.slot,
    d = record(field);
  // Firefox reports "forward" even at an empty caret. Do not invalidate an open release preview.
  if ((!work.drafts[slot] && !d.text) || JSON.stringify(work.drafts[slot]) === JSON.stringify(d)) {
    dirty = false;
    return;
  }
  const original = data.at;
  const task = queue.then(async () => {
    if (!field.isConnected || original !== data.at) return;
    $("#saved").textContent = "Guardando…";
    const s = await api("draft", { slot, ...d });
    work.version = s.version;
    work.drafts[slot] = d;
    $("#saved").textContent = "Guardado";
    dirty = false;
  });
  queue = task.catch((e) => {
    dirty = true;
    $("#saved").textContent = "Sin guardar";
    feedback(e.message);
  });
  return task;
}
async function flush() {
  await queue;
  for (const f of all("[data-slot]")) await persist(f);
}
window.addEventListener("beforeunload", (e) => {
  if (dirty) {
    e.preventDefault();
    e.returnValue = "";
  }
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden && work) flush().catch((e) => feedback(e.message));
});
async function mutate(op, q) {
  const r = await api(op, q);
  work = data.work = r.work;
}
async function load(at) {
  const main = $("main");
  main.inert = true;
  try {
    await enter(at);
  } finally {
    main.inert = false;
    if (data?.at && $("#product")) {
      $("#product").value = data.at[0];
      if (!layout.hideTalk && !dialog.open) $("#idea").focus({ preventScroll: true });
    }
  }
}
async function enter(at) {
  const result = await api("open", { at });
  data = result;
  work = data.work;
  review = null;
  pane = "talk";
  dirty = false;
  if (dialog.open) dialog.close();
  if (!work) {
    $("header").innerHTML = logo + "<b>DGF</b>";
    $("main").innerHTML =
      '<section class="welcome"><h1>Tu espacio de diseño</h1><p>Empieza con una idea o recupera un producto existente.</p>' +
      btn("new", "Nuevo producto", "plus", "primary") +
      "</section>";
    return;
  }
  if (!$("#talk")) return location.reload();
  selectedContext = {};
  intelligence = await api("info");
  layout = { ...defaults(), ...work.layout };
  if (data.speech) {
    try {
      DGF.configure(await api("interaction"));
    } catch {
      data.speech = false;
      feedback("Dictado no disponible.");
    }
  }
  experience = null;
  render();
  loadExperience();
  returnFromService();
}
function render() {
  const [key, id] = data.at;
  document.title = work.name + " · DGF";
  $("header").innerHTML =
    tool("toggle:nav", "Navegación", "panel") +
    logo +
    '<b>DGF</b><span class="crumb">' +
    esc(data.products[key]) +
    (id === "product" ? "" : "　/　" + esc(work.name)) +
    '</span><small id="saved"></small>' +
    tool("toggle:talk", "Conversación", "chat") +
    tool("toggle:side", "Actividad", "activity") +
    tool("settings", "Ajustes", "settings");
  $("nav").innerHTML =
    heading("Producto") +
    '<select id="product" aria-label="Producto">' +
    options(data.products, key) +
    "</select>" +
    row("new", "Nuevo producto", "plus") +
    heading("Iniciativas") +
    Object.entries(data.contexts)
      .filter(([i]) => i !== "product")
      .map(([i, name]) => row("switch:" + i, name, "layers", i === id ? "active" : ""))
      .join("") +
    row("start", "Nueva iniciativa", "plus") +
    row("suggest", "Descubrir iniciativas", "tree") +
    heading("Conversaciones") +
    row("switch:product", "General", "chat", id === "product" ? "active" : "") +
    (id === "product" ? "" : row("resume", "Retomar iniciativa", "chat")) +
    '<div class="bottom">' +
    row("govern", "Gobernanza", "book") +
    row("sources", "Archivos y fuentes", "clip") +
    row("docs", "Documentación DGF", "file") +
    row("settings", "Ajustes", "settings") +
    "</div>";
  $("aside").classList.remove("review");
  $("#talk").innerHTML =
    '<div id="history"><div class="reading"><small>' +
    esc(brief()?.type || "Producto") +
    " · " +
    esc(brief()?.status || "Conversación") +
    (work.localOnly ? " · Solo local" : "") +
    "</small><h1>" +
    esc(id === "product" ? data.products[key] : work.name) +
    '</h1><div id="messages"></div></div></div>' +
    '<div class="composer"><div id="attached"></div><textarea rows="3" id="idea" aria-label="Escribe una idea" placeholder="Escribe una idea o una pregunta…"></textarea><div class="line">' +
    tool("attach", "Adjuntar fuente", "clip") +
    tool("context", "Preparar contexto", "layers") +
    '<small id="contextCount"></small>' +
    '<select id="model" aria-label="Inteligencia"></select>' +
    '<span id="autoHelp" hidden><button type="button" aria-label="Acerca de Automático" aria-describedby="autoTooltip">ⓘ</button>' +
    '<span id="autoTooltip" role="tooltip" hidden>DGF selecciona el modelo adecuado para tu tarea, respetando tus preferencias de privacidad y consumo</span></span>' +
    '<span class="grow"></span>' +
    (data.speech ? tool("mic", "Dictar o detener", "mic") : "") +
    tool("send", "Enviar", "arrow", "primary") +
    '</div><small id="composerPlan" hidden></small></div>';
  selector();
  messages();
  activity();
  arrange();
  bind($("#idea"), "idea", work.drafts.idea, !layout.hideTalk);
  $("#product").onchange = (e) => execute(() => load([e.target.value, "product"]));
}
function messages() {
  $("#messages").innerHTML =
    work.messages
      .map(
        (m) =>
          '<article class="' +
          (m.author === "human" ? "mine" : "") +
          '"><small>' +
          esc(roles[m.author]) +
          " · " +
          date(m.date) +
          "</small>" +
          paragraph(m.text) +
          (m.route ? disclosure(m.route) : m.author === "model" ? "<small>Modelo, proveedor y consumo sin registro</small>" : "") +
          (brief() && m.author === "human"
            ? btn("use:" + work.messages.indexOf(m), "Llevar al Brief", "note", "use")
            : "") +
          (m.sources || [])
            .map((s) => row("attachment:" + s.id, work.sources.find((x) => x.id === s.id)?.name, "clip"))
            .join("") +
          "</article>",
      )
      .join("") || paragraph(brief()?.intent || "Puedes empezar escribiendo aquí.");
  $("#history").scrollTop = $("#history").scrollHeight;
  const sent = new Set(work.messages.flatMap((m) => m.sources || []).map((s) => s.id));
  $("#attached").innerHTML = work.sources
    .filter((s) => !sent.has(s.id))
    .map((s) => row("attachment:" + s.id, s.name, "clip"))
    .join("");
}
function activity() {
  $("aside").innerHTML =
    '<div class="line"><h2>Actividad</h2>' +
    tool("memory", "Design Memory", "memory") +
    "</div>" +
    (brief() ? row("brief", "Initiative Brief", "book") : "") +
    experienceSection() +
    '<div class="line">' +
    heading("Artefactos") +
    tool("create", "Nuevo artefacto", "plus") +
    "</div>" +
    allArtifacts()
      .map(([id, a]) =>
        btn(
          "review:" + id,
          "<span>" + esc(a.name) + "</span><small>" + a.versions.length + "</small>",
          "file",
          "row",
        ),
      )
      .join("") +
    heading("Contexto") +
    row(
      "sources",
      "Evidencia y fuentes · " +
        (data.pins.filter((p) => p.scope === "related").length + work.sources.length),
      "clip",
    ) +
    row("govern", "Criterios del producto", "book") +
    row("memory", "Design Memory", "memory") +
    (brief() ? row("pending", "Decisiones pendientes", "note") : "") +
    (work.annotations.length
      ? heading("Anotaciones") +
        work.annotations
          .slice()
          .reverse()
          .map((n) => row("review:" + n.id + ":" + n.index, "v" + (n.index + 1) + " · " + n.text, "note"))
          .join("")
      : "") +
    (work.updates.length
      ? heading("Actualizaciones") +
        work.updates
          .slice(-4)
          .reverse()
          .map(
            (u) =>
              '<small class="event">' +
              date(u.date) +
              " · " +
              esc(u.event) +
              " · " +
              esc(work.artifacts[u.id].name) +
              "</small>",
          )
          .join("")
      : "");
}
function arrange() {
  const mode = review ? layout.mode : "normal",
    small = narrow.matches;
  const hide = {
    nav: layout.hideNav || ["expand", "full"].includes(mode),
    talk: mode === "full" || layout.hideTalk,
    side: !review && layout.hideSide,
  };
  const order = layout.order.split(" ").filter((k) => (small ? k === (review ? "side" : pane) : !hide[k]));
  const main = $("main"),
    panels = { nav: $("nav"), talk: $("#talk"), side: $("aside") };
  for (const el of [...Object.values(panels), ...all(".handle")]) el.hidden = true;
  let columns = [],
    i = 0;
  const width = innerWidth;
  const nav = Math.min(Math.max(layout.nav, 184), Math.floor(width * 0.28));
  const remaining = width - (order.includes("nav") ? nav : 0);
  const side = Math.min(Math.max(layout.side, 255), Math.floor(remaining * 0.55));
  order.forEach((k, n) => {
    const el = panels[k];
    el.hidden = false;
    el.style.order = i++;
    const fixed =
      k === "nav"
        ? nav
        : k === "side" && order.includes("talk")
          ? mode === "expand"
            ? Math.max(remaining - side, remaining * 0.56)
            : side
          : null;
    columns.push(fixed && !small && order.length > 1 ? fixed + "px" : "minmax(0,1fr)");
    if (n < order.length - 1) {
      const next = order[n + 1],
        name = k === "nav" || next === "nav" ? "nav" : "side";
      const h = $("[data-size=" + name + "]");
      h.hidden = false;
      h.style.order = i++;
      h.dirSign = k === name ? 1 : -1;
      h.setAttribute("aria-valuenow", String(name === "nav" ? nav : side));
      columns.push("1px");
    }
  });
  main.style.gridTemplateColumns = columns.join(" ");
}
function saveLayout() {
  return mutate("layout", { layout });
}
function resize(h, delta) {
  const k = h.dataset.size;
  const sign = h.dirSign * (k === "side" && review && layout.mode === "expand" ? -1 : 1);
  layout[k] = Math.round(
    Math.min(
      k === "nav" ? innerWidth * 0.28 : innerWidth * 0.55,
      Math.max(k === "nav" ? 184 : 255, layout[k] + delta * sign),
    ),
  );
  arrange();
}
for (const h of all(".handle")) {
  h.onkeydown = (e) => {
    if (["ArrowLeft", "ArrowRight"].includes(e.key)) {
      e.preventDefault();
      resize(h, e.key === "ArrowLeft" ? -20 : 20);
      execute(saveLayout);
    }
  };
  h.onpointerdown = (e) => {
    h.setPointerCapture(e.pointerId);
    let x = e.clientX;
    h.onpointermove = (m) => {
      resize(h, m.clientX - x);
      x = m.clientX;
    };
  };
  h.onlostpointercapture = () => {
    h.onpointermove = null;
    execute(saveLayout);
  };
}
window.addEventListener("resize", () => {
  if (work) arrange();
});
function settings() {
  modal(
    "Ajustes",
    row("intelligence", "Inteligencia", "settings") +
      row("services", "GitHub y Vercel", "layers") +
      heading("Al revisar") +
      '<select id="mode" aria-label="Composición de revisión">' +
      options(
        { expand: "Expansión adaptativa", full: "Revisión dedicada", split: "División persistente" },
        layout.mode,
      ) +
      "</select>" +
      heading("Orden de las áreas") +
      '<select id="order" aria-label="Orden de las áreas">' +
      options(
        {
          "nav talk side": "Navegación · Conversación · Actividad",
          "nav side talk": "Navegación · Actividad · Conversación",
          "talk side nav": "Conversación · Actividad · Navegación",
          "side talk nav": "Actividad · Conversación · Navegación",
        },
        layout.order,
      ) +
      "</select>" +
      paragraph(
        "Arrastra los separadores o usa Tab y las flechas. Las preferencias se guardan en esta conversación.",
      ) +
      btn("apply", "Aplicar", "", "primary") +
      btn("reset", "Restaurar distribución"),
  );
}
function newProduct() {
  modal(
    "Nuevo producto",
    '<label>Nombre<input autofocus id="name" maxlength="120"></label><label>Origen<select id="folder">' +
      option("", "Desde cero") +
      data.folders.map((f, i) => option(i, "Adoptar · " + f)).join("") +
      "</select></label>" +
      '<div id="found"></div>' +
      paragraph(
        "Para adoptar una carpeta o repositorio local, inicia el servidor con --allow RUTA. Los documentos seleccionados se leen como referencias.",
      ) +
      btn("add", "Crear producto", "", "primary"),
  );
  $("#folder").onchange = async (e) => {
    const v = e.target.value;
    $("#found").innerHTML = "";
    if (v === "") return;
    try {
      const r = await api("discover", { folder: +v });
      if ($("#folder")?.value !== v) return;
      $("#found").innerHTML =
        paragraph(
          r.native
            ? "Se recuperará el Product DGF local."
            : "Se creará un Product DGF privado fuera de la carpeta.",
        ) +
        heading("Documentación detectada · " + r.files.length) +
        r.files
          .map(
            (f) =>
              '<label class="choice"><input type="checkbox" value="' + esc(f) + '">' + esc(f) + "</label>",
          )
          .join("");
    } catch (e) {
      feedback(e.message);
    }
  };
}
const fileInput =
  '<label>Archivo de texto (opcional)<input type="file" id="file" accept=".txt,.md,.markdown,.csv,.json"></label>';
async function fileValue() {
  const f = $("#file")?.files[0];
  if (!f) return;
  if (f.size > 200000) throw Error("Elige un archivo de texto de hasta 200 KB.");
  return { name: f.name, text: await f.text() };
}
let suggestions, recheck = false;
async function suggest(fresh = false) {
  recheck = fresh;
  const result = await api("suggest", { recheck });
  suggestions = result.candidates;
  const labels = {
    new: "Por revisar", later: "Más tarde", linked: "Vinculada", changed: "Hay cambios", ignore: "Ignorada",
  };
  const list = (states) => suggestions.map((s, i) =>
    states.includes(s.state) ? row("candidate:" + i, s.name + " · " + labels[s.state], "layers") : "",
  ).join("");
  const hidden = list(["ignore", "linked"]);
  modal(
    "Descubrir iniciativas",
    paragraph("Solo fuentes del producto y de General. La revisión es local. Tú decides qué incorporar.") +
      (list(["new", "changed", "later"]) || paragraph("Sin sugerencias pendientes.")) +
      (hidden ? "<details><summary>Vinculadas e ignoradas</summary>" + hidden + "</details>" : "") +
      (result.gaps.length ? heading("Cobertura incompleta") + paragraph(result.gaps.join("\n")) : "") +
      (fresh ? paragraph("Revisión de los archivos actuales. Los criterios originales siguen fijados.")
        : btn("rescan", "Releer versiones actuales de archivos adoptados", "update")) +
      paragraph("Para ampliar la búsqueda, adjunta un roadmap o una lista de iniciativas en General.") +
      row("guide:initiatives", "Formatos y alcance", "book"),
  );
}
function candidate(i) {
  const s = suggestions[i];
  const targets = Object.entries(data.contexts).filter(([key]) => key !== "product");
  const choose = (key, title) => btn("resolve:" + i + ":" + key, title);
  modal(
    s.name,
    btn("suggestBack", "Sugerencias", "back") +
      "<pre>" + esc(s.summary) + "</pre>" +
      (s.target
        ? row("switch:" + s.target, "Continuar · " + data.contexts[s.target], "chat") +
          (s.state === "changed" ? choose("refresh", "Actualizar contexto") : "")
        : s.state === "ignore" ? choose("restore", "Volver a revisar")
        : paragraph("La recuperación queda en Actividad y restringe la iniciativa al procesamiento local.") +
          (s.matches.length
            ? heading("Posible duplicado") +
              s.matches.map((id) => row("switch:" + id, "Continuar · " + data.contexts[id], "chat")).join("")
            : '<label>Estado inicial<input id="initialStatus" maxlength="120" value="' + esc(s.status) +
              '"></label><label>Tipo<select id="initialType">' +
              data.types.map((t) => option(t, t, t === "Other")).join("") + "</select></label>" +
              choose("create", "Incorporar iniciativa")) +
          (targets.length
            ? '<label>Iniciativa existente<select id="linkTarget">' +
              option("", "Elegir…", true) + options(Object.fromEntries(targets)) +
              "</select></label>" + choose("link", "Vincular sin cambiar el Brief")
            : "") +
          '<div class="line wrap">' + choose("later", "Revisar más tarde") + choose("ignore", "Ignorar") + "</div>"),
  );
}
function newInitiative() {
  modal(
    "Nueva iniciativa",
    '<label>Producto<select id="parent">' +
      options(data.products, data.at[0]) +
      '</select></label><label>Nombre<input id="name" autofocus maxlength="120"></label><label>Tipo<select id="type">' +
      data.types.map((t) => option(t, t, t === "Other")).join("") +
      '</select></label><label>Intención (opcional)<textarea id="intent"></textarea></label>' +
      fileInput +
      paragraph(
        "El Brief conservará las revisiones disponibles del producto. Puedes completarlo desde la conversación.",
      ) +
      btn("begin", "Iniciar conversación", "", "primary"),
  );
}
function showBrief() {
  const b = brief();
  modal(
    "Initiative Brief",
    heading(b.name) +
      paragraph(data.products[b.product] + " · " + b.type + " · v" + work.briefs.length) +
      "<small>" +
      esc(b.product) +
      " / " +
      esc(b.id) +
      "</small>" +
      Object.entries(labels)
        .map(
          ([k, t]) =>
            '<div class="line">' +
            heading(t) +
            tool("field:" + k, "Editar " + t, "note") +
            "</div>" +
            paragraph(b[k] || "Pendiente"),
        )
        .join("") +
      heading("Productos relacionados") +
      paragraph(b.related.map((r) => r.name + " · lectura").join(", ") || "Ninguno") +
      row("sources", "Evidencia · " + b.evidence.length, "clip") +
      row("govern", "Gobernanza · " + b.governance.length, "book") +
      row("download", "Guardar Brief JSON", "export"),
  );
}
function library(kind) {
  const docs = data.pins.map((p, i) => ({ ...p, i }));
  const b = brief();
  const list = (pins) =>
    pins
      .map((p) =>
        row(
          "pin:" + p.i,
          p.id + " · " + p.source.split("/").at(-1) + "\n" + p.status + " · " + p.revision.slice(0, 8),
        ),
      )
      .join("") || paragraph("Sin registros.");
  const related = docs.filter((p) => p.scope === "related"),
    global = docs.filter((p) => p.scope === "global"),
    local = docs.filter((p) => p.scope === "product");
  const mismatch =
    b &&
    JSON.stringify([...global, ...local].map((p) => p.id + p.revision).sort()) !==
      JSON.stringify(b.governance.map((p) => p.id + p.revision).sort());
  const files = work.sources
    .map((s) => row("attachment:" + s.id, s.name + " · " + s.revision.slice(0, 8), "clip"))
    .join("");
  const govern = kind === "govern";
  modal(
    govern ? "Gobernanza aplicable" : "Archivos y fuentes",
    '<input type="search" id="filter" aria-label="Buscar fuente" placeholder="Buscar por archivo, ID o estado…">' +
      (govern
        ? (mismatch
            ? paragraph("Cambios desde el Brief. Revisa las referencias antes de actualizar.") +
              btn("refresh", "Revisar cambios", "update")
            : "") +
          heading("Global DGF · revisiones vinculadas") +
          list(global) +
          (b ? "" : row("reference", "Vincular referencia global", "plus")) +
          heading("Product DGF") +
          list(local)
        : heading("En la conversación") +
          files +
          row("attach", "Adjuntar fuente", "plus") +
          heading("Producto relacionado · solo lectura") +
          list(related) +
          heading("Producto activo") +
          list(local)),
  );
  $("#filter").oninput = (e) => {
    for (const button of all("dialog .row"))
      button.hidden = !button.textContent.toLowerCase().includes(e.target.value.toLowerCase());
  };
}
function memory() {
  const b = brief(),
    last = work.messages.at(-1);
  const decisions = data.pins.filter(
    (p) =>
      p.scope !== "related" &&
      (p.kind === "decision" ||
        p.layer === "principles" ||
        p.layer === "guidelines" ||
        p.layer === "contracts" ||
        p.layer === "system" ||
        p.scope === "global"),
  );
  const nativeCases = data.pins
    .map((pin, i) => ({ pin, i }))
    .filter(({ pin }) => pin.kind === "dgf" && ["memory", "learning"].includes(pin.layer));
  modal(
    "Design Memory",
    heading("Objetivo") +
      paragraph(b?.intent || work.name) +
      (work.preferences?.length
        ? heading("Decisiones de uso") +
          work.preferences.map((p) => paragraph(date(p.date) + " · " + p.text)).join("")
        : "") +
      heading("Dónde nos quedamos") +
      paragraph(work.drafts.idea?.text || last?.text || "Conversación abierta") +
      (work.drafts.idea?.text
        ? paragraph("Borrador sin enviar")
        : last
          ? paragraph(roles[last.author] + " · " + date(last.date))
          : "") +
      (nativeCases.length
        ? heading("Memoria y aprendizaje del producto") +
          nativeCases.map(({ pin, i }) => row("pin:" + i, pin.id + " · " + pin.status, "memory")).join("")
        : "") +
      heading("Decisiones y criterios") +
      paragraph(
        decisions.map((p) => p.id + " · " + p.status + (p.review?.length ? " · revisar" : "")).join("\n") ||
          "Sin decisiones identificadas.",
      ) +
      (data.held ? paragraph("Hay objeciones abiertas.") : "") +
      (b
        ? heading("Requiere revisión") +
          paragraph(
            [b.humanApproval, b.exceptions, b.decisions].filter(Boolean).join("\n") || "Sin registrar",
          ) +
          heading("Design Learning · propuesta") +
          paragraph(b.learning || "Sin registrar") +
          row("learning", "Proponer aprendizaje", "note") +
          (work.proposals || [])
            .map(
              (p) =>
                heading("Pendiente · " + p.target + " · Brief v" + p.memory.version) +
                paragraph(Object.values(p.fields).join("\n")),
            )
            .join("") +
          row("brief", "Abrir Brief", "book")
        : "") +
      row("govern", "Global y producto", "book") +
      row("sources", "Evidencia", "clip") +
      heading("Actividad") +
      work.updates
        .slice()
        .reverse()
        .map((u) => paragraph(u.date + " · " + work.artifacts[u.id].name + " · " + u.event))
        .join(""),
  );
}
async function inspect(i) {
  const pin = data.pins[i];
  const body = pin.kind
    ? JSON.stringify(pin, null, 2)
    : (await api("source", { id: pin.id, revision: pin.revision })).text;
  modal(
    pin.id + " · " + pin.status,
    (pin.media ? "" : btn("cite:" + i, "Insertar referencia o selección en el borrador", "clip")) +
      paragraph(
        [pin.authority, pin.repository, pin.source, pin.commit, "SHA-256 " + pin.revision]
          .filter(Boolean)
          .join("\n"),
      ) +
      (pin.review?.length ? paragraph("Revisar · " + pin.review.join(", ")) : "") +
      (["image/jpeg", "image/png", "image/webp"].includes(pin.media)
        ? '<img alt="' + esc(pin.source) + '" src="' + esc(body) + '">'
        : "<pre>" + esc(body) + "</pre>"),
  );
}
function openReview(id, index) {
  const item = work.artifacts[id];
  if (!review)
    review = { id, history: $("#history").scrollTop, draft: record($("#idea")), side: $("aside").scrollTop };
  review.index = index ?? item.versions.length - 1;
  const { versions } = item,
    v = versions[review.index];
  const version = (r, i) =>
    "<article><small>v" +
    (i + 1) +
    " · " +
    esc(roles[r.author]) +
    " · " +
    date(r.date) +
    " · " +
    r.revision.slice(0, 8) +
    '</small><div class="copy" data-index="' +
    i +
    '">' +
    esc(r.text) +
    "</div></article>";
  const compare = review.compare && versions.length > 1,
    other = review.index === 0 ? 1 : review.index - 1;
  $("aside").innerHTML =
    '<div class="line sticky">' +
    btn("back", "Volver", "back") +
    tool("settings", "Ajustes", "settings") +
    "</div><h2>" +
    esc(item.name) +
    '</h2><div class="line wrap"><select id="revision" aria-label="Revisión">' +
    versions.map((r, i) => option(i, "v" + (i + 1), i === review.index)).join("") +
    "</select>" +
    (versions.length > 1 ? btn("compare", compare ? "Una revisión" : "Comparar", "compare") : "") +
    btn("annotate", "Anotar", "note") +
    (item.snapshot ? "" : btn("edit", "Editar", "file")) +
    tool("citeArt", "Citar en conversación", "clip") +
    "</div>" +
    '<div class="versions">' +
    (compare ? version(versions[other], other) : "") +
    version(v, review.index) +
    "</div>" +
    work.annotations
      .filter((n) => n.id === id && n.index === review.index)
      .map((n) => "<blockquote>" + esc(n.quote) + paragraph(n.text) + "</blockquote>")
      .join("");
  $("aside").classList.add("review");
  $("#revision").onchange = (e) => openReview(id, +e.target.value);
  arrange();
  $("aside").scrollTop = 0;
  $("[data-act=back]").focus();
}
function back() {
  const r = review;
  review = null;
  pane = layout.hideTalk ? "side" : "talk";
  $("aside").classList.remove("review");
  activity();
  arrange();
  $("aside").scrollTop = r.side;
  $("#history").scrollTop = r.history;
  const f = $("#idea");
  restore(f, f.saved || r.draft, !layout.hideTalk);
}
function edit() {
  const a = work.artifacts[review.id];
  $("aside").innerHTML =
    '<div class="line">' +
    btn("back", "Volver", "back") +
    btn("save", "Guardar revisión", "check", "primary") +
    "</div>" +
    heading(a.name + " · Edición a partir de v" + a.versions.length) +
    '<textarea id="editor" aria-label="Editar artefacto"></textarea>';
  bind($("#editor"), review.id, work.drafts[review.id] || { text: a.versions.at(-1).text }, true);
}
let anchor;
document.addEventListener("selectionchange", () => {
  const s = getSelection(),
    el = s.anchorNode?.parentElement?.closest(".copy");
  if (el && el.contains(s.focusNode) && s.toString())
    anchor = { index: +el.dataset.index, quote: s.toString(), element: el };
});
async function act(action) {
  const [op, k, n] = action.split(":");
  if (op.startsWith("experience")) return experienceAction(op, k);
  if (op.startsWith("service")) return serviceAction(op, k);
  if (op === "close") return dialog.close();
  if (op === "new") return newProduct();
  if (op === "add") {
    const v = $("#folder").value;
    const r = await api("product", {
      name: $("#name").value,
      folder: v === "" ? null : +v,
      files: all("#found input:checked").map((e) => e.value),
    });
    return load(r.at);
  }
  if (op === "suggest") return suggest();
  if (op === "rescan" || op === "suggestBack") return suggest(op === "rescan" || recheck);
  if (op === "candidate") return candidate(k);
  if (op === "resolve") {
    const { key, revision, state, target } = suggestions[k];
    const result = await api("recover", {
      key, revision, state, recheck, choice: n, target: target || $("#linkTarget")?.value,
      type: $("#initialType")?.value, status: $("#initialStatus")?.value,
    });
    return result.at ? load(result.at) : suggest(recheck);
  }
  if (op === "start") return newInitiative();
  if (op === "begin") {
    const r = await api("initiative", {
      at: [$("#parent").value, "product"],
      type: $("#type").value,
      name: $("#name").value,
      intent: $("#intent").value,
      evidence: await fileValue(),
    });
    return load(r.at);
  }
  if (op === "switch") return load([data.at[0], k]);
  if (op === "resume") {
    layout.hideTalk = false;
    pane = "talk";
    arrange();
    $("#idea").focus();
    return;
  }
  if (op === "toggle") {
    if (review) back();
    if (narrow.matches) pane = k;
    else {
      const prop = { nav: "hideNav", talk: "hideTalk", side: "hideSide" }[k];
      layout[prop] = !layout[prop];
      if (layout.hideTalk && layout.hideSide) layout[k === "talk" ? "hideSide" : "hideTalk"] = false;
      await saveLayout();
    }
    arrange();
    return;
  }
  if (op === "settings") return settings();
  if (
    [
      "intelligence",
      "provider",
      "favorites",
      "saveFavorites",
      "chatgptStart",
      "chatgptDone",
      "connect",
      "verify",
      "disconnect",
      "models",
      "prefs",
      "savePrefs",
      "rememberPref",
      "remember",
      "release",
    ].includes(op)
  )
    return intelligenceAction(op, k);
  if (["apply", "reset"].includes(op)) {
    layout = op === "reset" ? defaults() : { ...layout, mode: $("#mode").value, order: $("#order").value };
    await saveLayout();
    dialog.close();
    arrange();
    return;
  }
  if (op === "mic") {
    if ($("#idea + [role=status]")) return DGF.stop();
    $("#idea").focus();
    DGF.start($("#idea")).catch((e) => feedback(e.message));
    return;
  }
  if (op === "send") {
    const f = $("#idea"),
      mode = $("#model").value;
    if (!f.value.trim()) return f.focus();
    if (mode === "manual" && !manual) return pickModel();
    if (mode !== "native" && f.value.length > 6000)
      throw Error("Para consultar un modelo, acorta el mensaje a 6000 caracteres o elige Nativo.");
    f.readOnly = true;
    try {
      await mutate("send", {
        context: selectedContext,
        sources: all("#attached button").map((e) => e.dataset.act.split(":")[1]),
      });
      selectedContext = {};
      $("#contextCount").textContent = "";
      restore(f);
      messages();
      await routeAnswer({ mode, ...(mode === "manual" ? manual : {}) });
    } finally {
      f.readOnly = false;
      f.focus();
    }
    return;
  }
  if (op === "docs")
    return modal(
      "Documentación DGF",
      row("guide:base-dgf", "Base DGF · ocho colecciones") +
        row("guide:initiatives", "Productos e iniciativas") +
        row("guide:experience", "Accesos a la experiencia") +
        row("guide:service-connections", "Conectar GitHub y Vercel") +
        row("guide:memory", "Design Memory") +
        row("guide:authority-and-scope", "Autoridad y alcance"),
    );
  if (op === "guide") return modal(k, "<pre>" + esc((await api("guide", { name: k })).text) + "</pre>");
  if (op === "memory" || op === "pending") return memory();
  if (op === "brief") return showBrief();
  if (op === "learning")
    return modal(
      "Proponer aprendizaje",
      paragraph(
        "Vinculado al Brief actual. La propuesta seguirá aquí, pendiente de revisión humana. No se comparte ni modifica criterios.",
      ) +
        '<label>Destino propuesto<select id="target">' +
        options({ product: "Producto", global: "Global DGF" }, "product") +
        "</select></label>" +
        Object.entries({
          lesson: "Hipótesis",
          applies: "Aplicabilidad",
          limits: "Límites",
          counterevidence: "Contraevidencia o incertidumbre",
          next_test: "Próxima prueba",
        })
          .map(
            ([field, title]) =>
              "<label>" +
              title +
              '<input data-field="' +
              field +
              '" value="' +
              esc(field === "lesson" ? brief().learning : "") +
              '"></label>',
          )
          .join("") +
        btn("propose", "Guardar propuesta local", "", "primary"),
    );
  if (op === "propose") {
    await mutate("learning", {
      target: $("#target").value,
      fields: Object.fromEntries(all("[data-field]").map((e) => [e.dataset.field, e.value])),
    });
    return memory();
  }
  if (op === "use")
    return modal(
      "Llevar al Brief",
      paragraph("Se conserva el mensaje original. Revisa el texto antes de añadirlo al campo elegido.") +
        '<select id="destination" aria-label="Campo del Brief">' +
        options(
          Object.fromEntries(
            Object.entries(labels).filter(([k]) => !["status", "humanApproval"].includes(k)),
          ),
          "intent",
        ) +
        '</select><textarea id="value">' +
        esc(work.messages[+k].text) +
        "</textarea>" +
        btn("append", "Añadir al Brief", "", "primary"),
    );
  if (op === "append") {
    const field = $("#destination").value;
    await mutate("brief", { field, text: [brief()[field], $("#value").value].filter(Boolean).join("\n\n") });
    return showBrief();
  }
  if (op === "field")
    return modal(
      labels[k],
      paragraph(
        "Registro de trabajo. Las excepciones y la adopción requieren decisión humana independiente.",
      ) +
        '<textarea autofocus id="value">' +
        esc(brief()[k]) +
        "</textarea>" +
        btn("update:" + k, "Guardar", "", "primary"),
    );
  if (op === "update") {
    await mutate("brief", { field: k, text: $("#value").value });
    return showBrief();
  }
  if (op === "refresh")
    return modal(
      "Revisar cambios",
      paragraph("Referencias previas") +
        paragraph(
          brief()
            .governance.map((p) => p.id + " · " + p.revision)
            .join("\n"),
        ) +
        paragraph("Referencias actuales") +
        paragraph(
          data.pins
            .filter((p) => p.scope !== "related")
            .map((p) => p.id + " · " + p.revision)
            .join("\n"),
        ) +
        btn("repin", "Actualizar referencias del Brief"),
    );
  if (op === "repin") {
    await mutate("brief", { field: "governance" });
    return showBrief();
  }
  if (op === "download") {
    const a = document.createElement("a");
    a.download = "brief-" + scope() + ".json";
    a.href = URL.createObjectURL(new Blob([JSON.stringify(brief(), null, 2)], { type: "application/json" }));
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    return;
  }
  if (op === "sources" || op === "govern") return library(op);
  if (op === "reference")
    return modal(
      "Referencia global",
      paragraph(
        "Revisa el origen y el destino del paquete dgf share para " +
          data.at[0] +
          ". Se vincula solo como referencia.",
      ) +
        '<textarea aria-label="Paquete JSON" id="packet"></textarea>' +
        btn("link", "Confirmar referencia", "", "primary"),
    );
  if (op === "link") {
    await api("reference", { packet: JSON.parse($("#packet").value), confirm: true });
    await load(data.at);
    return library("govern");
  }
  if (op === "pin") return inspect(+k);
  if (op === "cite" || op === "citeArt") {
    const source = op === "cite" ? data.pins[k] : work.artifacts[review.id].versions[review.index];
    const el = op === "cite" ? $("dialog pre") : $('.copy[data-index="' + review.index + '"]');
    const sel = getSelection();
    const quote = el?.contains(sel.anchorNode) && el.contains(sel.focusNode) ? sel.toString() : "";
    const label = source.id || work.artifacts[review.id].name + " v" + (review.index + 1);
    const citation =
      (quote ? "«" + quote + "» " : "") + "[" + label + " · " + source.revision.slice(0, 12) + "]";
    dialog.close();
    if (review) back();
    layout.hideTalk = false;
    pane = "talk";
    arrange();
    const f = $("#idea");
    f.focus();
    f.setRangeText(citation, f.selectionEnd, f.selectionEnd, "end");
    f.dispatchEvent(new Event("input"));
    return persist(f);
  }
  if (op === "context") {
    const available = await api("options");
    return modal(
      "Preparar contexto",
      paragraph(
        "Elige solo lo necesario para este envío. Las referencias se guardan en el equipo. Para compartir con un proveedor externo revisarás el texto completo y el destino antes de autorizar.",
      ) +
        Object.entries(available)
          .map(
            ([key, item]) =>
              "<label>" +
              esc(item.label) +
              " · " +
              item.size +
              ' caracteres<select data-context="' +
              key +
              '">' +
              options(
                {
                  reference: "Guardar como referencia",
                  local: "Utilizar como contexto local",
                  ...(item.local ? {} : { review: "Revisar para el proveedor seleccionado" }),
                },
                selectedContext[key] || "reference",
              ) +
              "</select></label>",
          )
          .join("") +
        btn("insert", "Aplicar al próximo mensaje", "plus", "primary"),
    );
  }
  if (op === "insert") {
    selectedContext = Object.fromEntries(
      all("dialog [data-context]")
        .filter((el) => el.value !== "reference")
        .map((el) => [el.dataset.context, el.value]),
    );
    $("#contextCount").textContent = Object.keys(selectedContext).length || "";
    dialog.close();
    return $("#idea").focus();
  }
  if (op === "attachment") {
    const x = work.sources.find((s) => s.id === k);
    return modal(x.name, paragraph(x.revision) + paragraph(x.text));
  }
  if (op === "attach")
    return modal(
      "Adjuntar fuente",
      fileInput +
        paragraph("Se guarda como referencia. Para usar su texto, elige Preparar contexto.") +
        btn("upload", "Adjuntar", "", "primary"),
    );
  if (op === "upload") {
    const file = await fileValue();
    if (!file) throw Error("Selecciona un archivo.");
    await mutate("attach", file);
    dialog.close();
    messages();
    if (!review) activity();
    return;
  }
  if (op === "create")
    return modal(
      "Nuevo artefacto",
      '<label>Nombre<input id="name" autofocus></label><label>Contenido<textarea id="body"></textarea></label>' +
        btn("make", "Guardar", "", "primary"),
    );
  if (op === "make") {
    await mutate("artifact", { name: $("#name").value, text: $("#body").value });
    dialog.close();
    activity();
    return;
  }
  if (op === "review") return openReview(k, n === undefined ? undefined : +n);
  if (op === "compare") {
    review.compare = !review.compare;
    return openReview(review.id, review.index);
  }
  if (op === "back") return back();
  if (op === "edit") return edit();
  if (op === "save") {
    await mutate("save", { id: review.id });
    review.compare = false;
    return openReview(review.id);
  }
  if (op === "annotate") {
    const a =
      anchor?.element.isConnected && getSelection().toString() === anchor.quote
        ? anchor
        : { index: review.index, quote: "" };
    review.note = { index: a.index, quote: a.quote };
    return modal(
      "Anotar · v" + (a.index + 1),
      paragraph(a.quote || "Revisión completa") +
        '<textarea autofocus id="note" aria-label="Anotación"></textarea>' +
        btn("note", "Guardar anotación", "", "primary"),
    );
  }
  if (op === "note") {
    const { index, quote } = review.note,
      id = review.id;
    await mutate("annotate", {
      id,
      index,
      quote,
      revision: work.artifacts[id].versions[index].revision,
      text: $("#note").value,
    });
    dialog.close();
    return openReview(id, index);
  }
}
// Serialize explicit actions after draft writes. Never replay one in another context.
function execute(fn) {
  const at = data?.at;
  actions = actions
    .then(async () => {
      if (at !== data?.at) return;
      if (work) await flush();
      await fn();
    })
    .catch((e) => feedback(e.message));
  return actions;
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("button[data-act]");
  if (b) execute(() => b.isConnected && act(b.dataset.act));
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !dialog.open && review) execute(() => review && back());
  if (e.target.id === "idea" && e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
    e.preventDefault();
    execute(() => act("send"));
  }
});
window.addEventListener("DOMContentLoaded", () => execute(async () => {
  await load();
  await returnFromChatGPT();
}));
// Keep the editable target focused when the same control stops a take.
document.addEventListener("mousedown", (e) => {
  if (e.target.closest('[data-act=mic],[data-act=annotate],[data-act=citeArt],[data-act^="cite:"]'))
    e.preventDefault();
});
