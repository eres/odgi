"use strict";
const engines = {
  native: "Inteligencia nativa",
  ollama: "Ollama",
  openai: "OpenAI",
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
  connected: "Conectado · falta verificar",
  verified: "Verificado",
  unavailable: "No disponible",
  auth: "Autenticación necesaria",
  budget: "Saldo o cuota agotados",
  rate: "Límite temporal de solicitudes",
};
let intelligence,
  manual,
  release,
  selectedContext = {};
function disclosure(m) {
  if (!m) return "";
  const details = [m.reason, m.task];
  if (m.provider !== "native") {
    details.push(m.id);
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
        : m.usd == null
          ? "Costo desconocido"
          : "Costo estimado · USD " + m.usd,
    );
  }
  return (
    "<details><summary>" +
    esc(engines[m.provider]) +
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
    if (select.value === "manual") execute(pickModel);
  };
}
function pickModel() {
  const { providers, effective: p, remaining } = intelligence;
  const models = Object.entries(providers).flatMap(([id, e]) =>
    id === "ollama" || (p.privacy !== "local" && remaining && p.approved.includes(id))
      ? e.models.filter((m) => !intelligence.selected[id] || intelligence.selected[id].includes(m.id))
      : [],
  );
  if (!models.length) {
    selector();
    return showIntelligence("No hay modelos verificados con permiso y presupuesto para este contexto.");
  }
  modal(
    "Selección manual",
    '<label>Proveedor y modelo<select id="chosen">' +
      models.map((m, i) => option(i, engines[m.provider] + " · " + m.id)).join("") +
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
                        m.id +
                        " · texto" +
                        (m.efforts.length ? " · razonamiento " + m.efforts.join(", ") : ""),
                    )
                    .join("\n"),
                )
              : ""),
        )
        .join("") +
      paragraph(
        "Se verifican credenciales y catálogo compatible. La generación puede tener límites adicionales. Tras reiniciar, vuelve a verificar los servicios externos.",
      ) +
      heading("Preferencias y límites") +
      paragraph(
        policies[effective.privacy] +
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
function providerSetup(id) {
  const e = intelligence.providers[id],
    local = id === "ollama";
  const info = local
    ? "Se buscan modelos de texto instalados en 127.0.0.1. Confirma que confías en el servicio y que las inferencias permanecen en este equipo."
    : "Guarda una contraseña genérica en Acceso a Llaveros del servidor. Usa ODGI como nombre del ítem y " +
      (id === "openai" ? "OPENAI_API_KEY" : "AI_GATEWAY_API_KEY") +
      " como cuenta. También puedes definir esa variable en el proceso servidor. No pegues claves en la conversación.";
  modal(
    engines[id],
    heading(states[e.status]) +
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
      (e.status === "verified"
        ? paragraph(
            (local ? "Servicio local" : "Autenticación") +
              " y catálogo verificados. Generación verificada en esta sesión solo para los modelos indicados.",
          ) +
          e.models
            .map(
              (m) =>
                '<label><input type="checkbox" name="modelChoice" value="' +
                esc(m.id) +
                '" ' +
                (!intelligence.selected[id] || intelligence.selected[id].includes(m.id) ? "checked" : "") +
                ">" +
                esc(m.id) +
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
                (e.generated.includes(m.id) ? " · generación verificada" : " · generación pendiente") +
                "</label>",
            )
            .join("") +
          btn("models:" + id, "Guardar modelos del Workspace")
        : "") +
      paragraph(info) +
      (local
        ? ""
        : paragraph(
            id === "openai"
              ? "Necesitas una clave de API de OpenAI. La facturación es independiente de ChatGPT. Verificar consulta el catálogo de la cuenta."
              : "Necesitas una clave de Vercel AI Gateway. Verificar consulta saldo y catálogo. El destino admitido es OpenAI a través de Vercel.",
          )) +
      (e.status === "none" && !local
        ? btn("connect:" + id, "Conectar", "", "primary")
        : btn("verify:" + id, local ? "Detectar y verificar modelos" : "Verificar", "", "primary")) +
      (e.status !== "none" ? btn("disconnect:" + id, "Desconectar del Workspace") : "") +
      (e.status === "verified" ? btn("intelligence", "Configurar preferencias") : "") +
      btn("intelligence", "Volver"),
  );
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
      ["openai", "vercel"]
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
        "Los intentos fallidos cuentan. El límite de salida incluye razonamiento y puede interrumpir la respuesta. No es un tope monetario.",
      ) +
      btn("savePrefs:" + scopeKind, "Guardar preferencias", "", "primary") +
      btn("intelligence", "Cancelar"),
  );
}
async function intelligenceAction(op, k) {
  if (op === "intelligence") {
    intelligence = await api("info");
    return showIntelligence();
  }
  if (op === "provider") return providerSetup(k);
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
    feedback("Comprobando configuración…");
    intelligence = await api(op, { provider: k, revision: intelligence.revision });
    selector();
    if (op === "disconnect")
      return showIntelligence("Proveedor desconectado. La clave permanece en el servidor.");
    feedback("");
    return providerSetup(k);
  }
  if (op === "prefs") return preferences(k);
  if (op === "savePrefs") {
    const prefs = {
      privacy: $("#privacy").value,
      mode: $("#defaultMode").value,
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
async function routeAnswer(request) {
  feedback("Consultando…");
  const result = await api(request.ticket ? "release" : "route", {
    revision: intelligence.revision,
    ...request,
  });
  if (result.preview) {
    const p = result.preview;
    release = { ...request, ticket: p.ticket, version: work.version };
    feedback("");
    modal(
      "Autorizar envío externo",
      heading(engines[p.provider] + " · " + p.id) +
        paragraph(
          "Razonamiento · " +
            (p.effort || "predeterminado") +
            " · hasta " +
            p.limit +
            " tokens de salida · USD por millón de tokens (entrada / salida) " +
            p.rates.join(" / ") +
            ". Costo final desconocido. Revisa el contenido y los permisos de divulgación.",
        ) +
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
