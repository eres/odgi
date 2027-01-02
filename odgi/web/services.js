"use strict";
const serviceNames = { github: "GitHub", vercel: "Vercel" };
const serviceStates = {
  registered: "Aplicación registrada. Instálala en los repositorios que quieras consultar.",
  disconnected: "Sin conectar",
  connected: "Cuenta conectada",
  waiting: "Esperando autorización en el proveedor",
  verified: "Permisos de lectura verificados",
  permissions: "Revisa los permisos de solo lectura en el proveedor.",
  restricted: "El proveedor restringió el acceso. Revisa la instalación o vuelve a conectar.",
  canceled: "Autorización cancelada",
  unavailable: "Servicio no disponible. Intenta verificar de nuevo.",
  unverified: "No se pudieron verificar los permisos.",
  vault: "El almacén seguro de este equipo no está disponible.",
  revokedLocal: "Conexión retirada de ODGI. Revisa la revocación en el proveedor.",
};
let serviceView;

function serviceExternal(url, label) {
  return '<a href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">' + esc(label) + ' ↗</a>';
}

async function serviceSettings() {
  serviceView = await api("services");
  const { providers, bindings, context } = serviceView;
  modal("GitHub y Vercel", paragraph(context) + Object.entries(providers).map(([provider, state]) => {
    const binding = bindings[provider];
    const remote = state.install ? serviceExternal(state.install, "Elegir repositorios en GitHub") : "";
    const authorize = state.account ? "Reconectar" : state.state === "registered" ? "Autorizar cuenta" : "Conectar";
    return '<section class="service-provider"><h3>' + serviceNames[provider] + '</h3>' +
      paragraph(serviceStates[state.state] || serviceStates.unverified) +
      (state.account ? paragraph(state.account) : "") +
      (binding ? paragraph("Vinculado · " + binding.name) : "") +
      '<div class="service-actions">' + remote + btn("serviceOpen:" + provider, authorize, "arrow") +
      (state.account ? btn("serviceList:" + provider, "Verificar y elegir", "check") : "") +
      (binding ? btn("serviceUnbind:" + provider, "Quitar vínculo", "close") : "") + "</div>" +
      '<div class="service-actions">' + (state.account ? btn("serviceConfirmRevoke:" + provider, "Revocar conexión", "close") : "") +
      serviceExternal(state.manage, "Gestionar permisos en el proveedor") + "</div>" + "</section>";
  }).join(""));
}

function serviceStartView(provider, result) {
  if (!result.url) throw Error(serviceStates[result.state] || serviceStates.unavailable);
  modal(serviceNames[provider], paragraph("Autoriza la conexión en el proveedor y vuelve a Ajustes.") +
    serviceExternal(result.url, "Continuar en " + serviceNames[provider]) +
    btn("services", "Volver a comprobar", "update"));
}

function vercelRegistration() {
  const state = serviceView.providers.vercel;
  modal("Conectar Vercel", paragraph("Registra una integración externa de solo lectura para Proyecto, Despliegue e Instalación. Vercel te permite elegir los proyectos al autorizarla.") +
    serviceExternal("https://vercel.com/integrations/console", "Abrir el registro de Vercel") +
    paragraph("Configura esta URL de retorno en Vercel") + '<code class="service-callback">' + esc(state.callback) + "</code>" +
    '<div class="experience-form"><label>Slug de la integración <input id="service-slug" autocomplete="off"></label>' +
    '<label>Client ID <input id="service-client" autocomplete="off"></label>' +
    '<label>Client secret <input id="service-secret" type="password" autocomplete="off"></label>' +
    '<label><input id="service-confirmed" type="checkbox"> He configurado solo permisos de lectura</label></div>' +
    btn("serviceStartVercel", "Continuar", "arrow", "primary"));
}

async function serviceChoices(provider) {
  const result = await api("serviceList", { provider });
  if (result.state !== "verified") throw Error(serviceStates[result.state] || serviceStates.unavailable);
  const initial = serviceView.bindings[provider]?.id || serviceView.productBindings[provider]?.id || "";
  modal(serviceNames[provider], paragraph(serviceStates.verified) +
    (result.items.length ?
      '<label>Recurso <select id="service-resource">' + option("", "Seleccionar", !initial) +
      options(Object.fromEntries(result.items.map((x) => [x.id, x.name])), initial) + "</select></label>" +
      '<div id="service-scope"></div>' + btn("serviceBind:" + provider, "Vincular", "check", "primary") :
      paragraph("Esta instalación aún no tiene recursos disponibles. Elige los recursos en el proveedor.") +
      serviceExternal(serviceView.providers[provider].install || serviceView.providers[provider].manage,
        "Gestionar la instalación")));
  if (brief() && $("#service-resource")) {
    $("#service-resource").onchange = () => execute(() => chooseServiceDetails(provider));
    await chooseServiceDetails(provider);
  }
}

async function chooseServiceDetails(provider) {
  const resource = $("#service-resource").value;
  const box = $("#service-scope");
  box.replaceChildren();
  if (!resource) return;
  const result = await api("serviceDiscover", { provider, resource });
  if (!box.isConnected || $("#service-resource")?.value !== resource) return;
  if (!result.branches) throw Error(serviceStates[result.state] || serviceStates.unavailable);
  const selected = serviceView.bindings[provider]?.id === resource ? serviceView.bindings[provider] : {};
  const branchOptions = Object.fromEntries(result.branches.map((k) => [k, k]));
  const select = (name, label, choices, current) => '<label>' + label + ' <select id="service-' + name + '">' +
    option("", "Seleccionar", !current) + options(choices, current ?? "") + "</select></label>";
  box.innerHTML = '<div class="experience-form">' +
    select("previewBranch", "Rama de vista previa", branchOptions, selected.previewBranch) +
    select("stagingBranch", "Rama de staging", branchOptions, selected.stagingBranch) +
    select("productionBranch", "Rama de producción", branchOptions, selected.productionBranch) +
    (provider === "github" ? select("pull", "PR", Object.fromEntries(result.pulls.map((x) => [
      String(x.id), "#" + x.id + " · " + x.title + " · " + x.branch,
    ])), selected.pull ? String(selected.pull) : "") : "") + "</div>";
}

async function serviceAction(op, provider) {
  if (op === "services") return serviceSettings();
  if (op === "serviceOpen") {
    if (provider === "vercel" && !serviceView.providers.vercel.account) return vercelRegistration();
    return serviceStartView(provider, await api("serviceStart", { provider }));
  }
  if (op === "serviceStartVercel") {
    const secret = $("#service-secret");
    const result = await api("serviceStart", {
      provider: "vercel", slug: $("#service-slug").value.trim(), client: $("#service-client").value.trim(),
      secret: secret.value, confirmed: $("#service-confirmed").checked,
    });
    secret.value = "";
    return serviceStartView("vercel", result);
  }
  if (op === "serviceList") return serviceChoices(provider);
  if (op === "serviceConfirmRevoke") {
    return modal("Revocar conexión", paragraph("El Workspace dejará de consultar este servicio en todos los productos e iniciativas.") +
      serviceExternal(serviceView.providers[provider].manage, "Gestionar permisos en el proveedor") +
      btn("serviceRevoke:" + provider, "Confirmar revocación", "close", "primary"));
  }
  const selection = {};
  if (op === "serviceBind") {
    selection.resource = $("#service-resource").value;
    if (!selection.resource) throw Error("Elige el recurso primero.");
    for (const field of ["previewBranch", "stagingBranch", "productionBranch", "pull"]) {
      const value = $("#service-" + field)?.value;
      if (value) selection[field] = field === "pull" ? Number(value) : value;
    }
  }
  const result = await api(op, { provider, serviceVersion: serviceView.serviceVersion, ...selection });
  if (result.state && !["disconnected", "registered", "revokedLocal"].includes(result.state))
    throw Error(serviceStates[result.state] || serviceStates.unavailable);
  experience = null;
  drawExperience();
  loadExperience();
  await serviceSettings();
  if (result.state === "revokedLocal") feedback(serviceStates.revokedLocal);
}

function returnFromService() {
  const provider = location.hash.match(/^#service=(github|vercel)$/)?.[1];
  if (!provider) return;
  history.replaceState(null, "", location.pathname);
  serviceSettings().catch((e) => feedback(e.message));
}
