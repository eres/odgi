"use strict";
const engines = {
  native: "Inteligencia nativa",
  ollama: "Ollama",
  chatgpt: "ChatGPT",
  openai: "OpenAI API",
  vercel: "Vercel AI Gateway",
};
const modes = {
  native: "Nativo",
  auto: "Automático",
  local: "Solo local",
  economy: "Económico",
  advanced: "Avanzado",
};
const policies = {
  local: "Solo local",
  ask: "Preguntar antes de cada envío externo",
  approved: "Permitir proveedores externos aprobados",
};
const states = {
  none: "Sin configurar",
  detected: "Detectado",
  verified: "Verificado",
  unavailable: "No disponible",
  missing: "Falta una clave de API",
  invalid: "Formato de clave inválido",
  auth: "Clave rechazada",
  permissions: "Permisos insuficientes",
  storage: "Almacén de credenciales no disponible",
  catalog: "Sin modelos compatibles",
  catalog_error: "Catálogo no disponible",
  instance: "Instancia sin autorización",
  budget: "Saldo o cuota agotados",
  rate: "Límite temporal de solicitudes",
  sign_in: "Inicia sesión de nuevo",
  consent: "Uso del plan sin autorizar",
  connected: "Sesión de ChatGPT conectada",
  oauth_state: "Inicio de sesión caducado o no reconocido",
  code_expired: "Caducó el código de ChatGPT",
  identity: "No se pudo verificar la cuenta de ChatGPT",
  identity_verifier: "Verificación de identidad no disponible en el servidor",
  plan_ineligible: "Cuenta o workspace no elegible",
  plan_policy: "Acceso al plan restringido",
  plan_limit: "Límite del plan de ChatGPT alcanzado",
  plan_capability: "Solicitud incompatible con el plan",
  plan_response: "Respuesta de ChatGPT incompleta o no verificable",
  plan_accounts: "Límite de cuentas guardadas alcanzado",
  revocation: "Sesión cerrada en ODGI. Revocación en ChatGPT pendiente",
};
const automaticRoutes = {
  chatgpt: "Plan de ChatGPT",
  local: "Solo local",
  openai: "OpenAI API · facturación por uso",
  vercel: "Vercel AI Gateway · facturación por uso",
};
const consumptionLabels = { local: "Local", plan: "Plan de ChatGPT", api: "API facturada" };
function routeConsumption(provider) {
  return provider === "chatgpt" ? "plan" : ["openai", "vercel"].includes(provider) ? "api" : "local";
}
const manageUsage = '<a href="https://chatgpt.com/settings/usage" target="_blank" rel="noopener noreferrer">Administrar uso</a>';

function planRecovery(status) {
  return {
    consent: "Continúa con tu cuenta y autoriza el uso del plan en ChatGPT. El consentimiento para enviar trabajo se pide en ODGI.",
    sign_in: "Vuelve a iniciar sesión con la cuenta que quieres utilizar.",
    auth: "ChatGPT no pudo autenticar la sesión. Inicia sesión de nuevo con la cuenta elegida.",
    oauth_state: "Vuelve a Ajustes e inicia sesión desde este navegador.",
    code_expired: "Vuelve a iniciar sesión para solicitar otro código.",
    identity: "Comprueba qué cuenta seleccionaste y vuelve a iniciar sesión.",
    identity_verifier: "Pide al operador que habilite OpenSSL en el servidor para verificar el inicio de sesión.",
    plan_ineligible: "Confirma el plan y el workspace elegidos. En Business, consulta al administrador sobre la elegibilidad y los permisos de ODGI.",
    plan_policy: "Revisa el acceso a ODGI, el uso del plan y los límites con el administrador del workspace.",
    plan_limit: "Revisa el límite del plan o de ODGI en ChatGPT y vuelve a verificar cuando esté disponible.",
    plan_capability: "Elige otro modelo compatible en Ajustes → Inteligencia.",
    revocation: "Puedes revocar el acceso de ODGI desde los ajustes de ChatGPT.",
  }[status] || recovery(status, false);
}
function recovery(status, local) {
  return {
    missing: "Introduce una clave de API de este proveedor y elige Conectar.",
    invalid: "Copia la clave completa sin espacios internos ni saltos de línea.",
    auth: local ? "La instancia solicita autenticación. Elige otra instancia autorizada."
      : "El proveedor rechazó esta clave. Introduce una clave de API vigente del mismo proveedor.",
    permissions: local ? "La instancia no permite consultar sus modelos. Revisa el acceso o elige otra instancia."
      : "Revisa que la clave tenga permiso para consultar el catálogo y, en Gateway, el saldo del equipo. Luego verifica.",
    storage: "Desbloquea la sesión del servidor y vuelve a intentar la operación. Si persiste, pide revisar el almacén seguro del sistema.",
    unavailable: local ? "Abre Ollama en el equipo que aloja ODGI y vuelve a verificar."
      : "Comprueba la conexión del servidor y vuelve a verificar en unos minutos.",
    catalog: local ? "Instala un modelo de texto en Ollama y vuelve a verificar."
      : "Revisa qué modelos tiene disponibles la cuenta. ODGI habilita los que cumplen su contrato de compatibilidad.",
    catalog_error: "El catálogo no se pudo leer. Vuelve a verificar y, si continúa, revisa el estado del servicio.",
    instance: "Selecciona una de las instancias autorizadas por el servidor.",
    budget: "Revisa el saldo, la cuota o el presupuesto en el panel del proveedor. Luego verifica.",
    rate: "Espera unos minutos y vuelve a verificar.",
  }[status] || "";
}
let intelligence,
  manual,
  release,
  selectedContext = {};
dialog.addEventListener("close", () => {
  if (!dialog.open && $("#providerKey")) $("#providerKey").value = "";
});
function disclosure(m) {
  if (!m) return "";
  const provider = engines[m.provider] || m.provider;
  const model = m.name || m.id;
  const label = [model === provider ? "" : model, provider, consumptionLabels[m.consumption || routeConsumption(m.provider)]];
  const details = [m.reason, m.task];
  if (m.provider !== "native") {
    if (model !== m.id) details.push(m.id);
    if (m.effort) details.push("Razonamiento · " + m.effort);
    details.push(
      "Tokens reportados · entrada " +
        (m.input ?? "desconocida") +
        " · salida " +
        (m.output ?? "desconocida"),
    );
    details.push(
      m.provider === "ollama"
        ? "Ejecución local · sin tarifa de API"
        : m.provider === "chatgpt" ? "Plan de ChatGPT · cuota o créditos autorizados en ChatGPT"
        : m.usd == null
          ? "Costo desconocido"
          : "Costo estimado · USD " + m.usd,
    );
  }
  return (
    "<details><summary>" +
    esc(label.filter(Boolean).join(" · ")) +
    "</summary>" +
    paragraph(details.join("\n")) +
    "</details>"
  );
}
function selector() {
  const select = $("#model");
  select.innerHTML = options({ ...modes, manual: "Manual" }, intelligence.prefs.mode);
  manual = null;
  select.onchange = () => {
    composerConsumption();
    if (select.value === "manual") execute(pickModel);
  };
  composerConsumption();
}
function composerConsumption() {
  const select = $("#model"), mode = select.value;
  const { billing, approved, privacy } = intelligence.effective;
  const provider = mode === "manual" ? manual?.manual[0] :
    ["auto", "economy", "advanced"].includes(mode) && privacy !== "local" && approved.includes(billing) ? billing : null;
  const hint = $("#composerPlan");
  const label = automaticRoutes[provider];
  hint.innerHTML = label ? "Vía externa · " + esc(label) + (provider === "chatgpt" ? " · " + manageUsage : "") : "";
  hint.hidden = !label;

  const help = $("#autoHelp"), tip = $("#autoTooltip"), button = $("#autoHelp button");
  help.hidden = mode !== "auto";
  tip.hidden = true;
  if (help.hidden) select.removeAttribute("aria-describedby");
  else select.setAttribute("aria-describedby", tip.id);
  const show = () => (tip.hidden = false);
  button.onfocus = show;
  button.onclick = show;
  help.onpointerenter = show;
  button.onblur = () => (tip.hidden = !help.matches(":hover"));
  help.onpointerleave = () => (tip.hidden = document.activeElement !== button);
  button.onkeydown = (event) => {
    if (event.key === "Escape") {
      event.stopPropagation();
      tip.hidden = true;
    }
  };
}
function pickModel() {
  const { providers, effective: p, remaining } = intelligence;
  const eligible = Object.entries(providers).flatMap(([id, e]) =>
    e.enabled && e.status === "verified" &&
    (id === "ollama" || (p.privacy !== "local" && remaining && p.approved.includes(id)))
      ? e.models.filter((m) => !intelligence.selected[id] || intelligence.selected[id].includes(m.id))
      : [],
  );
  const key = (m) => JSON.stringify([m.provider, m.id]);
  const models = [...new Map(eligible.map((m) => [key(m), m])).values()];
  if (!models.length) {
    selector();
    return showIntelligence("No hay modelos verificados con permiso y presupuesto para este contexto.");
  }
  const saved = new Set(intelligence.favorites.saved.map((m) => JSON.stringify(m)));
  const groups = { favorites: [], others: [] };
  models.forEach((m, i) => {
    const group = saved.has(key(m)) ? groups.favorites : groups.others;
    group.push(option(i, [m.name || m.id, engines[m.provider], consumptionLabels[routeConsumption(m.provider)]].join(" · ")));
  });
  const choices = groups.favorites.length ?
    '<optgroup label="Favoritos">' + groups.favorites.join("") + '</optgroup>' +
      (groups.others.length ? '<optgroup label="Otros modelos">' + groups.others.join("") + '</optgroup>' : "") :
    groups.others.join("");
  modal(
    "Selección manual",
    '<label>Proveedor y modelo<select id="chosen">' +
      choices +
      '</select></label><label>Razonamiento<select id="effort"></select></label>' +
      btn("choose", "Usar en esta conversación", "", "primary"),
  );
  const chosen = $("#chosen");
  chosen.onchange = () =>
    ($("#effort").innerHTML =
      option("", "Automático") + models[+chosen.value].efforts.map((e) => option(e, e)).join(""));
  chosen.onchange();
  $("dialog [data-act=choose]").onclick = (e) => {
    e.stopPropagation();
    const model = models[+chosen.value];
    manual = { manual: [model.provider, model.id], effort: $("#effort").value };
    composerConsumption();
    dialog.close();
  };
  dialog.addEventListener(
    "close",
    () => {
      if (!manual) selector();
    },
    { once: true },
  );
}
function showIntelligence(note = "") {
  const { providers, effective, remaining } = intelligence;
  composerConsumption();
  modal(
    "Inteligencia",
    (note ? paragraph(note) : "") +
      heading("Inteligencia nativa") +
      paragraph(
        "ODGI conserva ideas, abre vistas y consulta el Brief y Design Memory en este equipo. Los modelos locales añaden redacción y análisis. Los seguimientos pueden incluir la respuesta anterior. El contexto adicional exige revisión antes de salir del equipo. Los externos permiten abordar tareas complejas con autorización.",
      ) +
      heading("Proveedores del Workspace") +
      Object.entries(providers)
        .map(
          ([id, e]) =>
            row(
              "provider:" + id,
              engines[id] + " · " + states[e.status],
              e.status === "verified" ? "check" : "plus",
            ) +
            (e.models.length
              ? paragraph(
                  e.models
                    .map(
                      (m) =>
                        (m.name || m.id) +
                        " · texto" +
                        (m.efforts.length ? " · razonamiento " + m.efforts.join(", ") : ""),
                    )
                    .join("\n"),
                )
              : ""),
        )
        .join("") +
      paragraph(
        "Verificar consulta credenciales y modelos. Los permisos de envío y los límites de uso se ajustan por separado.",
      ) +
      heading("Preferencias y límites") +
      row("favorites", "Modelos favoritos", "check") +
      paragraph(
        policies[effective.privacy] +
          " · Vía automática · " + automaticRoutes[effective.billing] +
          " · " +
          (effective.approved.map((id) => engines[id]).join(", ") || "Sin destinos externos aprobados") +
          " · " +
          remaining +
          " envíos externos disponibles hoy (UTC)." +
          (effective.privacy !== "local" && !remaining ? " Límite de solicitudes alcanzado." : ""),
      ) +
      row("prefs:product", "Producto · " + data.products[data.at[0]], "settings") +
      (brief() ? row("prefs:initiative", "Iniciativa · " + work.name, "settings") : "") +
      row("rememberPref", "Recordar una decisión en Design Memory", "memory") +
      btn("close", "Listo", "", "primary"),
  );
}
function favoriteInputs() {
  const { groups, minimum, saved, suggested } = intelligence.favorites;
  const selected = new Set([...saved, ...suggested].map((pair) => JSON.stringify(pair)));
  const description = minimum < 5 ? "Puedes guardar los modelos disponibles. Con cinco o más, elige entre cinco y diez."
    : "Elige de cinco a diez modelos. Automático prefiere los favoritos compatibles dentro de la vía autorizada.";
  modal("Modelos favoritos", paragraph(description) +
    (groups.length ? '<p id="favoriteCount" role="status"></p><div id="favoriteChoices">' + groups.map((group, index) => {
      const model = group[0];
      const pick = group.findIndex((m) => selected.has(JSON.stringify([m.provider, m.id])));
      const check = '<label><input type="checkbox" name="favorite" value="' + index + '"' +
        (pick !== -1 ? " checked" : "") + '> ' + esc(model.name) +
        (group.length === 1 ? " · " + esc(engines[model.provider]) + (model.available ? "" : " · no disponible") : "") + "</label>";
      if (group.length === 1) return check;
      return check + '<label>Proveedor de ' + esc(model.name) + '<select data-favorite-provider="' + index + '">' +
        group.map((m, pos) => option(pos, engines[m.provider] + " · " + consumptionLabels[routeConsumption(m.provider)] +
          (m.available ? "" : " · no disponible"), pick === pos)).join("") + "</select></label>";
    }).join("") + '</div>' + btn("saveFavorites", "Guardar favoritos", "", "primary") :
      paragraph("Verifica un proveedor para añadir sus modelos.")) + btn("intelligence", "Volver"));
  if (!groups.length) return;
  const update = () => {
    const count = all('input[name="favorite"]:checked').length;
    $("#favoriteCount").textContent = `${count} de 10 favoritos seleccionados`;
    $('button[data-act="saveFavorites"]').disabled = count < minimum || count > 10;
  };
  $("#favoriteChoices").onchange = update;
  update();
}
function chatgptControls(e, status) {
  const accounts = intelligence.chatgptAccounts;
  const active = accounts.find((a) => a.active);
  return paragraph("Para trabajo cotidiano, selecciona tu workspace de ChatGPT Business si tiene habilitado el uso del plan. Las solicitudes usan la cuota o los créditos que ChatGPT tenga autorizados.") +
    (active ? paragraph("Cuenta activa · " + active.label) : "") +
    (accounts.length ? '<label>Cuenta para iniciar sesión<select id="chatgptAccount">' +
      accounts.map((a) => option(a.id, a.label, a.active)).join("") + option("", "Añadir otra cuenta o workspace") +
      "</select></label>" : "") +
    btn(status === "code_expired" ? "chatgptStart:retry" : "chatgptStart", "Continue with ChatGPT", "", "primary") +
    (e.enabled ? btn("verify:chatgpt", e.status === "plan_limit" ? "Ya revisé mi uso · verificar catálogo" : "Verificar catálogo") : "") +
    paragraph("La conexión permite consultar el catálogo. Cada envío de trabajo requiere su propia revisión.") +
    "<p>" + manageUsage + "</p>";
}
function providerSetup(id, notice = "", outcome = "") {
  const e = intelligence.providers[id], local = id === "ollama", verified = e.status === "verified";
  const guidance = id === "chatgpt" ? planRecovery(outcome || e.status) : recovery(e.status, local);
  const { choices, origin } = intelligence.ollama;
  modal(
    engines[id],
    '<p id="providerStatus" tabindex="-1" role="status">' + esc(notice || states[e.status]) + '</p>' +
      (notice ? paragraph(states[e.status]) : "") +
      (guidance ? paragraph(guidance) : "") +
      (e.checks?.authentication === "verified" ? paragraph("Credencial verificada.") : "") +
      (Object.keys(e.excluded || {}).length
        ? "<details><summary>Modelos no habilitados · " +
          Object.keys(e.excluded).length +
          "</summary>" +
          paragraph(
            Object.entries(e.excluded)
              .map(([name, reason]) => name + " · " + reason)
              .join("\n"),
          ) +
          "</details>"
        : "") +
      (e.models.length
        ? paragraph(
            verified ? "Modelos compatibles. Se indica el estado de generación de esta sesión."
              : "Modelos encontrados. El proveedor debe estar verificado para utilizarlos.",
          ) +
          e.models
            .map(
              (m) =>
                (verified ? '<label><input type="checkbox" name="modelChoice" value="' +
                esc(m.id) +
                '" ' +
                (!intelligence.selected[id] || intelligence.selected[id].includes(m.id) ? "checked" : "") +
                ">" : "<p>") +
                esc(m.name || m.id) +
                (m.context
                  ? esc(
                      " · contexto " +
                        m.context +
                        " · salida " +
                        m.output +
                        " · USD por millón (entrada / salida) " +
                        m.rates.join(" / "),
                    )
                  : "") +
                (verified ? (e.generated.includes(m.id) ? " · generación verificada" : " · generación pendiente") +
                  "</label>" : "</p>"),
            )
            .join("") +
          (verified ? btn("models:" + id, "Guardar modelos del Workspace") : "")
        : "") +
      (id === "chatgpt" ? chatgptControls(e, outcome) : local
        ? '<label>Instancia de Ollama<select id="ollamaOrigin">' +
          choices.map((url) => option(url, url === choices[0] ? "Local predeterminada" : url, url === origin)).join("") +
          "</select></label>" + paragraph("Ollama se ejecuta en el equipo que aloja ODGI. Conéctalo para usar sus modelos de texto.") +
          btn("verify:" + id, e.enabled ? "Verificar o actualizar instancia" : "Conectar Ollama", "", "primary")
        : paragraph(id === "openai"
            ? "Usa una clave de API de OpenAI. Su facturación es independiente de ChatGPT."
            : "Usa una clave de Vercel AI Gateway. Se comprueban el saldo del equipo y los modelos de OpenAI disponibles a través de Vercel.") +
          '<label>Clave de API<input type="password" id="providerKey" autocomplete="new-password" spellcheck="false" autocapitalize="none" maxlength="4096"></label>' +
          paragraph("La clave se guarda en el servidor. Conectar consulta el servicio sin generar contenido ni autorizar envíos.") +
          btn("connect:" + id, e.enabled ? "Actualizar clave" : "Conectar", "", "primary") +
          btn("verify:" + id, e.enabled ? "Verificar" : "Verificar clave existente")) +
      (e.enabled || e.cleanup ? btn("disconnect:" + id, e.cleanup ? "Reintentar desconexión" : "Desconectar") : "") +
      btn("intelligence", "Volver"),
  );
  $("#providerStatus").focus();
}
function preferences(scopeKind) {
  const parent = scopeKind === "product",
    pref = parent ? intelligence.parent : intelligence.prefs;
  modal(
    parent ? "Preferencias del producto" : "Preferencias de la iniciativa",
    paragraph(
      parent
        ? "Estos permisos y límites restringen también a todas las iniciativas. El modo se aplica a General."
        : "Cada iniciativa comienza en local. Para autorizar un envío externo, habilita el destino y fija límites en ambos ámbitos.",
    ) +
      '<label>Modo predeterminado<select id="defaultMode">' +
      options(modes, pref.mode) +
      "</select></label>" +
      paragraph(
        "Automático es el recomendado con proveedores configurados. Solo local limita el procesamiento al equipo. Económico acorta las respuestas y excluye el nivel de mayor costo. Avanzado prioriza el razonamiento.",
      ) +
      '<label>Privacidad<select id="privacy">' +
      options(policies, pref.privacy) +
      "</select></label>" +
      paragraph(
        "El contexto añadido y los seguimientos externos requieren una vista previa. Al permitir envíos automáticos autorizas ese contenido según las condiciones de cada proveedor.",
      ) +
      '<label>Consumo externo en selección automática<select id="billing">' +
      options(automaticRoutes, pref.billing) + "</select></label>" +
      paragraph("Se utiliza solo la vía externa seleccionada. OpenAI API y Vercel también están disponibles mediante Selección manual.") +
      ["chatgpt", "openai", "vercel"]
        .map(
          (id) =>
            '<label><input type="checkbox" name="approved" value="' +
            id +
            '" ' +
            (pref.approved.includes(id) ? "checked" : "") +
            " " +
            (intelligence.providers[id].status === "none" ? "disabled" : "") +
            "> Aprobar " +
            engines[id] +
            "</label>",
        )
        .join("") +
      '<label>Intentos externos por día UTC (0–1000)<input type="number" min="0" max="1000" id="daily" value="' +
      pref.daily +
      '"></label>' +
      '<label>Máximo de tokens por respuesta (128–8192)<input type="number" min="128" max="8192" id="tokens" value="' +
      pref.tokens +
      '"></label>' +
      paragraph(
        "Los intentos fallidos cuentan. Los proveedores API reciben el tope de salida. Con el plan de ChatGPT, ODGI solo puede limitar la respuesta que acepta. Consulta su cuota en ChatGPT.",
      ) +
      btn("savePrefs:" + scopeKind, "Guardar preferencias", "", "primary") +
      btn("intelligence", "Cancelar"),
  );
}
async function intelligenceAction(op, k) {
  if (op === "intelligence") {
    intelligence = await api("info", { detect: true });
    return showIntelligence();
  }
  if (op === "provider") {
    if (k === "chatgpt" && intelligence.providers.chatgpt.welcome) return welcomeChatGPT();
    return providerSetup(k);
  }
  if (op === "favorites") return favoriteInputs();
  if (op === "saveFavorites") {
    const models = all('input[name="favorite"]:checked').map((el) => {
      const providerChoice = $(`[data-favorite-provider="${el.value}"]`);
      const entry = intelligence.favorites.groups[+el.value][providerChoice ? +providerChoice.value : 0];
      return [entry.provider, entry.id];
    });
    intelligence = await api("favorites", { revision: intelligence.revision, models });
    return showIntelligence("Favoritos guardados.");
  }
  if (op === "chatgptStart") {
    const result = await api("chatgptStart", { revision: intelligence.revision,
      account: $("#chatgptAccount")?.value || null, retry: k === "retry" });
    if (result.operation) return providerSetup("chatgpt", states[result.operation], result.operation);
    const url = new URL(result.authorize);
    if (url.origin !== "https://auth.openai.com" || url.pathname !== "/api/accounts/authorize")
      throw Error("No se pudo abrir el inicio de sesión oficial de ChatGPT.");
    location.assign(url.href);
    return;
  }
  if (op === "chatgptDone") return providerSetup("chatgpt");
  if (op === "models") {
    intelligence = await api("models", {
      provider: k,
      revision: intelligence.revision,
      models: all("input[name=modelChoice]:checked").map((el) => el.value),
    });
    selector();
    return showIntelligence("Modelos guardados.");
  }
  if (["connect", "verify", "disconnect"].includes(op)) {
    const field = $("#providerKey"), instance = $("#ollamaOrigin");
    const args = { provider: k, revision: intelligence.revision };
    if (op === "connect" && field) {
      const secret = field.value.trim();
      field.value = "";
      if (!secret) {
        field.focus();
        return feedback("Introduce la clave de API o elige Verificar clave existente.");
      }
      args.credential = secret;
    } else if (field) {
      field.value = "";
    }
    if (instance && op === "verify") args.origin = instance.value;
    feedback("Comprobando configuración…");
    intelligence = await api(op, args);
    selector();
    if (!dialog.open) return feedback("");
    if (intelligence.operation && intelligence.operation !== intelligence.providers[k].status) {
      const status = intelligence.operation;
      if (k === "chatgpt") return providerSetup(k, states[status], status);
      return providerSetup(k, states[status] + ". " + recovery(status, k === "ollama"));
    }
    if (op === "disconnect") return showIntelligence("Proveedor desconectado.");
    if (k === "chatgpt" && intelligence.providers.chatgpt.welcome) return welcomeChatGPT();
    feedback("");
    return providerSetup(k);
  }
  if (op === "prefs") return preferences(k);
  if (op === "savePrefs") {
    const prefs = {
      privacy: $("#privacy").value,
      mode: $("#defaultMode").value,
      billing: $("#billing").value,
      daily: $("#daily").valueAsNumber,
      tokens: $("#tokens").valueAsNumber,
      approved: all("input[name=approved]:checked").map((el) => el.value),
    };
    await api("preferences", {
      revision: intelligence.revision,
      at: k === "product" ? [data.at[0], "product"] : data.at,
      prefs,
    });
    intelligence = await api("info");
    selector();
    return showIntelligence("Preferencias guardadas.");
  }
  if (op === "rememberPref") {
    return modal(
      "Decisión de uso",
      paragraph(
        "Se conservará en Design Memory de esta conversación. Este texto no cambia permisos ni límites.",
      ) +
        '<textarea id="preference" maxlength="500" autofocus aria-label="Preferencia"></textarea>' +
        btn("remember", "Recordar", "", "primary"),
    );
  }
  if (op === "remember") {
    await mutate("remember", { text: $("#preference").value });
    return memory();
  }
  if (op === "release" && release) {
    const request = release;
    release = null;
    dialog.close();
    const field = $("#idea");
    field.readOnly = true;
    try {
      await routeAnswer(request);
    } finally {
      field.readOnly = false;
      field.focus();
    }
  }
}
async function welcomeChatGPT() {
  intelligence = await api("chatgptWelcome", { revision: intelligence.revision, provider: "chatgpt" });
  modal("Puedes usar tu plan de ChatGPT", paragraph("Las solicitudes elegibles usan la cuota o los créditos autorizados en ChatGPT. Elige los permisos de cada producto e iniciativa en Ajustes.") +
    "<p>" + manageUsage + "</p>" + btn("chatgptDone", "Entendido", "", "primary"));
}
async function returnFromChatGPT() {
  const status = new URLSearchParams(location.hash.slice(1)).get("chatgpt");
  if (!status || !work) return;
  history.replaceState(null, "", location.pathname);
  intelligence = await api("info", { detect: true });
  if (intelligence.providers.chatgpt.welcome) return welcomeChatGPT();
  providerSetup("chatgpt", status === "connected" ? "" : states[status], status === "connected" ? "" : status);
}
async function routeAnswer(request) {
  feedback("Consultando…");
  const billing = request.billing || intelligence.effective.billing;
  const result = await api(request.ticket ? "release" : "route", {
    revision: intelligence.revision,
    billing,
    ...request,
  });
  if (result.preview) {
    const p = result.preview;
    release = { ...request, billing, ticket: p.ticket, version: work.version };
    feedback("");
    modal(
      "Autorizar envío externo",
      heading(engines[p.provider] + " · " + (p.name || p.id) + " · " + consumptionLabels[p.consumption]) +
        (p.provider === "chatgpt" ? paragraph("La solicitud usa el plan de ChatGPT y los créditos autorizados en tu cuenta. ODGI acepta hasta " +
          p.limit + " tokens de salida. ChatGPT controla el consumo y esta integración no puede fijar un tope en el proveedor.") +
          "<p>" + manageUsage + "</p>" : paragraph(
          "Razonamiento · " +
            (p.effort || "predeterminado") +
            " · hasta " +
            p.limit +
            " tokens de salida · USD por millón de tokens (entrada / salida) " +
            p.rates.join(" / ") +
            ". Costo final desconocido. Revisa el contenido y los permisos de divulgación.",
        )) +
        "<pre>" +
        esc(p.text) +
        "</pre>" +
        btn("release", "Enviar una vez", "", "primary") +
        btn("close", "Conservar en local"),
    );
    dialog.addEventListener(
      "close",
      () => {
        if (release?.ticket === p.ticket) {
          release = null;
          api("cancelPreview", { ticket: p.ticket }).catch(() =>
            feedback("La vista previa caduca en cinco minutos."),
          );
        }
      },
      { once: true },
    );
    return;
  }
  if (result.work) {
    work = data.work = result.work;
    messages();
  }
  feedback(result.note ? "Idea guardada en este equipo." : "");
  if (result.view) await act(result.view);
}
