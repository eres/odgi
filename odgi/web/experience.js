"use strict";
const experienceLabels = {
  preview: "Vista previa",
  production: "Producción",
  staging: "Staging",
  pull: "PR",
  repository: "Repositorio",
};
const experienceStatus = {
  ready: "Revisión confirmada por el proveedor",
  current: "Despliegue activo del proyecto",
  pending: "Despliegue pendiente",
  failed: "Despliegue fallido",
  restricted: "Acceso restringido",
  notFound: "El proveedor no encuentra la referencia o no permite consultarla.",
  unverified: "Despliegue sin verificar",
  undeployed: "Merge sin despliegue verificado",
  same: "La vista previa apunta a producción. Vincula una URL distinta.",
  mismatch: "El PR y la rama autorizada no coinciden.",
  missing: "Todavía no hay una vista previa vinculada.",
  route: "Indica la ruta de la iniciativa para buscar una vista previa.",
};
let experience, experienceRequest = 0;

function experienceLink(link, label) {
  const name = esc(label);
  return `<a href="${esc(link.url)}" target="_blank" rel="noopener noreferrer"
      aria-label="${name} (abre en otra pestaña)" data-experience-link>${name} <span aria-hidden="true">↗</span></a>`;
}

function experienceSection() {
  if (!brief())
    return row("experienceEdit", "URL de producción", "", "experience-product");
  return `<section class="experience" aria-labelledby="experience-heading">
    <div class="line"><h3 id="experience-heading">Experiencia</h3><span class="grow"></span>
    ${tool("experienceRefresh", "Actualizar experiencia", "update")}
    ${tool("experienceEdit", "Editar accesos", "settings")}</div>
    <div id="experience-body">${experienceBody()}</div>
  </section>`;
}

function experienceBody() {
  if (!experience) return '<small role="status">Consultando accesos…</small>';
  if (experience.error) return `<small role="status">${esc(experience.error)}</small>`;
  const { rows, history, checked } = experience;
  const line = (key) => {
    const row = rows[key];
    const { link, observed, state, change } = row;
    const label = experienceLabels[key];
    const version = (l) => l.revision ? ` · <code title="${esc(l.revision)}">${esc(l.revision.slice(0, 12))}</code>` : "";
    const recordButton = (id) => id ? tool("experiencePin:" + id, "Registrar revisión de " + label, "memory") : "";
    const info = (l) => (l.restricted ? "Acceso restringido · " : "") +
      (l.source === "manual" ? "Enlace manual" :
        l.source === "product" ? "URL del producto" : l.source === "vercel" ? "Vercel" : "GitHub");
    const secondary = ["pull", "repository"].includes(key);
    const status = state && !(key === "staging" && state === "ready") ? `<small role="status"><span>${esc(experienceStatus[state])}</span>${
      change && (state !== "ready" || change !== link?.revision) ? ` · <code title="${esc(change)}">${esc(change.slice(0, 12))}</code>` : ""}</small>` : "";
    if (!link && !state && key !== "production") return "";
    if (!link && key === "production" && !state) return '<div><small>Producción sin vincular</small></div>';
    return `<div class="experience-access" data-access="${key}">
      ${link ? `<div class="line">${experienceLink(link, label)}${recordButton(row.record)}</div>
        ${!secondary || link.restricted ? `<small>${info(link)}${version(link)}</small>` : ""}` : `<strong>${label}</strong>`}
      ${link?.access ? experienceLink({ url: link.access }, "Iniciar sesión") : ""}
      ${observed ? `<div class="line">${experienceLink(observed, "Último despliegue disponible")}
         ${recordButton(row.observedRecord)}</div><small>${info(observed)}${version(observed)}</small>` : ""}
      ${link?.source === "vercel" && ["pending", "failed", "unverified", "undeployed"].includes(state) ?
         "<small>Último despliegue disponible</small>" : ""}
      ${status}
      ${!link && key === "preview" ? btn("experienceEdit", "Vincular vista previa", "", "experience-add") : ""}
    </div>`;
  };
  return line("preview") + line("production") + '<div class="experience-secondary">' +
    line("staging") + '<div class="experience-related">' + ["pull", "repository"].map(line).join("") + "</div></div>" +
    (history.length ? btn("experienceHistory", "Revisiones evaluadas", "memory") : "") +
    (checked ? `<small>Consulta · <time datetime="${esc(checked)}">${esc(new Date(checked).toLocaleTimeString("es"))}</time></small>` : "");
}

function drawExperience() {
  const target = $("#experience-body");
  if (target) target.innerHTML = experienceBody();
}

function loadExperience() {
  if (!brief()) return;
  const at = data.at;
  const seq = ++experienceRequest;
  const refresh = $('[data-act="experienceRefresh"]');
  if (refresh) refresh.setAttribute("aria-busy", "true");
  api("experience", { at }).then((result) => {
    if (at !== data.at || seq !== experienceRequest) return;
    experience = result;
    drawExperience();
  }).catch((e) => {
    if (at !== data.at || seq !== experienceRequest) return;
    experience = { error: e.message };
    drawExperience();
  }).finally(() => {
    if (refresh) refresh.removeAttribute("aria-busy");
  });
}

function experienceEditor(result) {
  const { settings, version } = result;
  const input = (name, text, value, type = "text") =>
    `<label>${text}<input id="experience-${name}" type="${type}" value="${esc(value || "")}"></label>`;
  if (!brief()) return modal(
    "URL de producción",
    '<div class="experience-form">' + input("base", "URL del producto", settings.base, "url") + "</div>" +
      btn("experienceSave:" + version, "Guardar", "", "primary"),
  );
  const fields = (key) => {
    const link = settings.links?.[key] || {};
    return `<fieldset><legend>${experienceLabels[key]}</legend>
      ${input(key, "URL", link.url, "url")}
      ${["preview", "production", "staging"].includes(key) ?
        input(key + "-revision", "Revisión, si se conoce", link.revision) +
        input(key + "-access", "Página de acceso, si se requiere", link.access, "url") : ""}
      <label><input id="experience-${key}-restricted" type="checkbox" ${link.restricted ? "checked" : ""}>
        Requiere acceso</label></fieldset>`;
  };
  modal("Vincular experiencia",
    '<div class="experience-form">' + input("path", "Ruta de la iniciativa", settings.path) +
      `<label><input id="experience-inherit" type="checkbox" ${settings.inherit !== false ? "checked" : ""}>
      Mostrar producción del producto</label></div><div class="experience-form">${fields("preview")}
      <details><summary>Producción y accesos secundarios</summary>
      ${Object.keys(experienceLabels).slice(1).map(fields).join("")}</details></div>` +
      btn("experienceSave:" + version, "Guardar enlaces", "", "primary"));
  $("#experience-preview").focus();
}

async function experienceAction(op, key) {
  if (op === "experienceRefresh") return loadExperience();
  if (op === "experienceEdit") {
    const settings = experience?.settings ? experience : await api("experience", { settingsOnly: true });
    return experienceEditor(settings);
  }
  if (op === "experienceSave") {
    const value = (name) => $("#experience-" + name)?.value || "";
    const checked = (name) => $("#experience-" + name).checked;
    const settings = brief() ? {
      path: value("path"),
      inherit: checked("inherit"),
      links: Object.fromEntries(Object.keys(experienceLabels).map((k) => [k, {
        url: value(k), revision: value(k + "-revision"), access: value(k + "-access"),
        restricted: checked(k + "-restricted"),
      }])),
    } : { base: value("base") };
    await api("experienceSettings", { settings, versionExperience: key });
    dialog.close();
    experience = null;
    drawExperience();
    loadExperience();
    return feedback("Accesos guardados.");
  }
  if (op === "experienceHistory") return modal(
    "Revisiones evaluadas",
    '<ul class="experience-history">' + experience.history.slice().reverse().map((item) =>
      `<li>${experienceLink(item, experienceLabels[item.role])}
       <code>${esc(item.revision)}</code><small>${esc(new Date(item.date).toLocaleString("es"))}${
        item.restricted ? " · Acceso restringido" : ""}</small></li>`).join("") + "</ul>",
  );
  if (op === "experiencePin") {
    const row = Object.values(experience?.rows || {}).find((r) => r.record === key || r.observedRecord === key);
    if (!row) return;
    const link = row.record === key ? row.link : row.observed;
    return modal("Registrar revisión evaluada",
      paragraph(link.url) + (link.revision ? paragraph(link.revision) :
        '<label>Revisión que evaluaste <input id="experience-reviewed" autofocus maxlength="160"></label>') +
      btn("experienceRecord:" + key, "Registrar revisión", "", "primary"));
  }
  if (op === "experienceRecord") {
    await api("experienceRecord", { record: key, revision: $("#experience-reviewed")?.value });
    dialog.close();
    loadExperience();
    return feedback("Revisión registrada.");
  }
}

// Native links retain browser/tab behavior, including keyboard and middle-click opening.
document.addEventListener("mousedown", (e) => {
  if (e.button === 0 && e.target.closest("[data-experience-link]")) e.preventDefault();
});
