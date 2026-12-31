"use strict";
const $ = selector => document.querySelector(selector);
const all = selector => [...document.querySelectorAll(selector)];
const esc = text => String(text ?? "").replace(/[&<>"']/g, c =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);
const paths = {
  panel:"M4 3h16q2 0 2 2v14q0 2-2 2H4q-2 0-2-2V5q0-2 2-2M9 3v18",
  layers:"m2 8 10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5",
  down:"m6 9 6 6 6-6", up:"m6 15 6-6 6 6", right:"m9 5 7 7-7 7",
  arrow:"M12 20V4m-7 7 7-7 7 7", back:"M20 12H4m7-7-7 7 7 7",
  plus:"M12 4v16M4 12h16", close:"m6 6 12 12M6 18 18 6",
  book:"M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  file:"M5 2h9l5 5v15H5zM14 2v6h5M9 12h6M9 16h5",
  chat:"M21 11a9 9 0 0 1-13 8l-6 2 2-6a9 9 0 1 1 17-4Z",
  activity:"M2 12h5l4-9 4 18 3-9h4",
  settings:"M3 7h4m4 0h10M3 17h11m4 0h3M11 7a2 2 0 1 1-4 0 2 2 0 0 1 4 0M18 17a2 2 0 1 1-4 0 2 2 0 0 1 4 0",
  mic:"M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0zM5 10v2a7 7 0 0 0 14 0v-2M12 19v3",
  clip:"m21 11-9 9A6 6 0 0 1 3.5 11.5l9-9a4 4 0 0 1 5.6 5.6L9 17.2a2 2 0 0 1-2.8-2.8l8-8",
  compare:"M10 4H3v16h7zM14 4h7v16h-7z", note:"M4 20l5-1L21 7l-4-4L5 15zM14 6l4 4",
  memory:"M3 10a9 9 0 1 1 2 8M3 4v6h6M12 7v6l3 2",
  update:"M20 10a8 8 0 0 0-15-2l-2 3m0-6v6h6M4 14a8 8 0 0 0 15 2l2-3m0 6v-6h-6",
  check:"m4 12 5 5L20 6", expand:"M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6",
  tree:"M4 3v15h6M4 7h6m1-3h9v6h-9zm0 11h9v6h-9z",
  export:"M12 2v13m-5-5 5 5 5-5M3 15v6h18v-6"
};
const icon = name => name ? `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name]}"/></svg>` : "";
const btn = (action, label, glyph="", cls="", title="") =>
  `<button data-act="${esc(action)}" class="${cls}" ${title ? `aria-label="${esc(title)}" title="${esc(title)}"` : ""}>${icon(glyph)}${label}</button>`;
const tool = (a, label, glyph, cls="") => btn(a,"",glyph,"tool "+cls,label);
const logo = `<svg class="logo" viewBox="0 0 32 32" aria-hidden="true"><path fill="currentColor" d="M2 16A14 14 0 0 1 16 2v14L2 30zM30 16a14 14 0 0 1-14 14V16L30 2z"/><path fill="var(--pink)" d="M2 16h14V2zM16 30l14-14H16z"/></svg>`;
const names = {A:"Expansión adaptativa", B:"Revisión dedicada", C:"División persistente", X:"Exploración libre"};
const url = new URL(location.href);
const mode = Object.hasOwn(names,url.searchParams.get("mode")) ? url.searchParams.get("mode") : "A";
const other = url.searchParams.get("product")==="1";
const product = other ? "Espacio de prueba" : "ODGI Workspace";
const prefix = "odgi-eval-v1/";
const key = m => prefix+Number(other)+"/"+m;
const browserId = localStorage[prefix+"id"] ||= crypto.randomUUID().replaceAll("-","");
const trial = browserId+"-"+mode+"-"+Number(other);
const saved = m => JSON.parse(localStorage.getItem(key(m)) || "{}");
const defaults = () => ({nav:238, side:332, sections:["versions","updates","notes"]});
const recent = ["Idea nueva","Continuidad al volver","Espacio para pensar"];
const regions = {nav:"Navegación", hero:"Inicio", input:"Captura de ideas", activity:"Actividad", thread:"Conversación anterior"};
const titles = ["Empezar con una idea","Retomar el hilo"];
const state = Object.assign({
  layout:defaults(), name:"ODGI DGF", thread:0, pane:"talk", drafts:{}, messages:{}, notes:[],
  updates:0, samples:{}, survey:{}, events:[], theme:"light", accent:"violet"
},saved(mode));
const s = state;
const dialog = $("dialog");
dialog.addEventListener("close",()=>{if(!dialog.open) dialog.replaceChildren();});
const review = () => s.review;
const layout = () => review()?.layout || s.layout;
const pad = n => "0"+(Number(n)+1);
const activeNote = () => s.notes.find(n=>n.id===review()?.note);
const slot = () => !review() ? "idea"+s.thread : review().note || "revision"+review().rev;
const draft = () => s.drafts[slot()] ||= {text:"",files:[],start:0,end:0,scroll:0};
const narrow = matchMedia("(max-width: 840px)");
const medium = matchMedia("(max-width: 1119px)");
let setup, criteria, noticeTimer, storageFull=false;

function feedback(text) {
  $("#notice").textContent=text;
  clearTimeout(noticeTimer);
  noticeTimer=setTimeout(()=>$("#notice").textContent="",5500);
}
// A stale tab must not replace a newer draft or overwrite a completed trial.
let previous=localStorage.getItem(key(mode));
function save() {
  if(previous!==localStorage.getItem(key(mode))) {
    storageFull=true;
    feedback("Otra pestaña modificó esta sesión. Copia tus cambios y recarga.");
    return;
  }
  try {
    const next=JSON.stringify(s);
    localStorage.setItem(key(mode),next);
    previous=next;
    storageFull=false;
  }
  catch { storageFull=true; feedback("Sin espacio local. Copia el texto antes de salir."); }
}
async function api(action, data={}) {
  if (["interaction","voice"].includes(action) && !setup?.speech)
    return {scope:trial,personal:{language:"es",shortcut:""},items:[]};
  const res=await fetch("/api",{method:"POST",headers:{"Content-Type":"application/json","X-Trial":"adaptive"},
    body:JSON.stringify({...data,action,trial})});
  const value=await res.json();
  if(!res.ok) throw Error(value.error || "Servicio no disponible.");
  return value;
}
function measure(event) {
  if (!s.measure || other) return;
  s.events.push({event,ms:Date.now()-s.epoch,width:innerWidth});
}
function go(m, sandbox=other) {
  save();
  if(storageFull) return;
  url.searchParams.set("mode",m);
  url.searchParams.set("product",Number(sandbox));
  location.assign(url);
}
function modal(title, content) {
  dialog.innerHTML=`<div class="line"><h2 id="dialogTitle">${title}</h2>${tool("close","Cerrar","close")}</div>${content}`;
  if(!dialog.open) dialog.showModal();
  dialog.scrollTop=0;
  dialog.querySelector("[autofocus]")?.focus();
}
function trialBar() {
  $("#trial").innerHTML=`<div class="trialName">${icon("layers")} Evaluación <span>· 0.1</span></div>
    <div class="switch">${["A","B","C"].map(m=>btn("mode:"+m,m,"",mode===m?"chosen":"",m+" · "+names[m])).join("")}
    ${btn("free","Libre","",mode==="X"?"chosen":"")}</div>
    <span class="variant">${names[mode]}</span>
    ${btn("survey","<span>Evaluar</span>","note","survey","Evaluar composición")}`;
}
const groups = [
  ["Fundamentos",["Principios","Directrices"]],
  ["Experiencia",["Patrones","Sistema de diseño","Contratos de componentes"]],
  ["Práctica",["Evaluación","Design Memory","Aprendizajes"]]
];
function navigation() {
  const files=layout().tree;
  return `<div class="line brand">${logo}<strong>${esc(s.name)}</strong>${tool("nav","Contraer navegación","panel")}</div>
    ${btn("product",esc(product)+icon("down"),"layers","product")}
    ${btn("thread:0","Nueva idea","plus","row "+(!s.thread&&!review()?"selected":""))}
    <div class="navLabel line">${files?"Archivos":"Documentos"}${tool("tree",files?"Ver conceptos":"Ver archivos",files?"book":"tree")}</div>
    ${other ? '<p>Sin documentos</p>' : files ? `<details open><summary>docs/practice</summary>
    ${["workspace-design","base-dgf"].map((v,i)=>btn(i?"base":"doc:0",v+".md","file","row")).join("")}</details>
    <details open><summary>maintainers/design</summary>${btn("doc:2","adaptive-interaction.md","file","row")}${btn("doc:6","continuity.md","file","row")}</details>` :
    groups.map(([title,items],i)=>`<details><summary>${icon("book")}${title}${icon("right")}</summary>
      ${items.map(t=>btn("doc:"+groups.flatMap(g=>g[1]).indexOf(t),t,"","row sub")).join("")}</details>`).join("")}
    <div class="navLabel">Conversaciones</div>
    ${other?"":recent.slice(1).map((name,i)=>btn("thread:"+(i+1),name,"chat","row "+(s.thread===i+1?"selected":""))).join("")}
    <div class="foot">${other?"":btn("doc:6","Design Memory","memory","row")}
      ${btn("settings","Ajustes","settings","row")}</div>`;
}
function ribbon() {
  return `<svg class="ribbon" viewBox="0 0 170 96" aria-hidden="true">${Array.from({length:38},(_,i)=>
    `<path stroke="color-mix(in srgb,var(--accent) ${98-i*2}%,var(--pink))" d="M${8+i*.48} ${56+i*.43} C${44+i*.6} ${-78+i*4.7} ${100-i*.4} ${174-i*4.1} ${162-i*.5} ${30+i*.56}"/>`).join("")}</svg>`;
}
function composer() {
  const d=draft();
  return `<div class="composer">
    <div id="files">${d.files.map((name,i)=>btn("remove:"+i,esc(name),"close","chip")).join("")}</div>
    <textarea id="idea" aria-label="Idea" placeholder="Escribe una idea o pregunta." rows="3"></textarea>
    <div class="line actions">${tool("attach","Adjuntar referencia","clip")}
    <select id="model" aria-label="Modelo local"><option value="">Sin IA</option>${setup.models.map(m=>`<option>${esc(m)}</option>`).join("")}</select>
    ${tool("mic","Dictar localmente","mic")}${tool("send","Añadir a la conversación","arrow","primary")}</div></div>`;
}
function conversation() {
  const r=review(), n=activeNote(), messages=s.messages[slot()]||[];
  const intro=!r && !s.thread && !messages.length;
  return `<div class="line head">${btn("menu",esc(product),"panel","mobileBrand")}
    <strong>${r?"Conversación":recent[s.thread]}</strong>
    ${tool("talk","Ocultar conversación","chat","hideTalk")}</div>
    <div class="flow" id="flow">${intro ? `<div class="welcome">${ribbon()}<h1>¿Qué tienes en mente?</h1></div>` :
    `<div class="history">
      ${r ? `<small>Pantalla inicial · Propuesta ${pad(r.rev)}</small>
        ${n ? btn("note:"+n.id,esc(regions[n.region])+" · "+esc(n.text),"note","quote") :
        "<h2>"+titles[r.rev]+"</h2>"}` :
        s.thread ? `<p>${s.thread===1?"¿Cómo recupero una idea sin perder mi lugar?":"Quiero poder empezar sin atender avisos."}</p>` : ""}
      ${messages.map(m=>`<article><small>${esc(m.author)}</small><p>${esc(m.text)}</p><small>${esc(m.files?.join(" · "))}</small></article>`).join("")}
    </div>`}
    ${composer()}</div>`;
}
function preview(rev) {
  return `<div class="preview" aria-hidden="true"><div class="mini">
    <div>${logo}<b>ODGI DGF</b><i></i><i></i><i></i><i></i></div>
    <div>${rev?'<b>Retomar el hilo</b><i></i><i></i>':ribbon()+"<b>¿Qué tienes en mente?</b>"}<div class="miniInput">+ <em></em></div></div>
    <div>Actividad${rev?"<i></i><i></i><i></i>":""}</div></div></div>`;
}
function activity() {
  const sections={
    versions:`<div class="line"><h2>Pantalla inicial</h2></div><p class="muted">Dos propuestas experimentales</p>
      ${titles.map((t,i)=>btn("open:"+i,preview(i)+`<span class="caption"><small>${pad(i)}</small>${t}${icon("right")}</span>`,"","tile")).join("")}
      ${btn("compare","Comparar propuestas","compare","soft wide")}`,
    notes:noteList(),
    updates:s.updates ? btn("news","Actualización simulada","activity","row") : ""
  };
  return `<div class="line head">${icon("activity")}<strong>Actividad</strong>${tool("activity","Ocultar actividad","panel")}</div>
    <div class="inbox">${other||s.thread===2 ? '<p class="muted">Sin actividad en este contexto.</p>' :
      layout().sections.map(id=>sections[id]?`<section>${sections[id]}</section>`:"").join("")}</div>`;
}
function specimen(i) {
  const r=review(), sample=s.samples[i] ||= {};
  function region(id,html) {
    const count=s.notes.filter(n=>n.rev===i && n.region===id).length;
    const pin=btn("pin:"+i+":"+id,(count?String(count):"+"),"","pin", "Anotar "+regions[id]+" · "+pad(i));
    return `<div class="region ${id} ${count?"marked":""}">${pin}<div ${r.marking?"inert":""}>${html}</div></div>`;
  }
  return `<section class="spec" aria-label="Propuesta ${pad(i)}">
    <div class="line specName"><small>${pad(i)}</small><strong>${titles[i]}</strong>
      ${tool("solo:"+i,"Ver solo "+pad(i),"expand")}</div>
    <div class="frame ${r.marking?"marking":""}">
      ${region("nav",`<div class="brand">${logo}<b>ODGI DGF</b></div>
        ${btn("sample:"+i+":menu","ODGI Workspace"+icon("down"),"layers","row")}
        ${sample.menu?"<p>Producto activo de la prueba</p>":""}
        ${btn("sample:"+i+":docs","Documentos","book","row")}
        ${sample.docs?"<p>Principios · Directrices · Evaluación</p>":""}
        ${btn("sample:"+i+":memory","Design Memory","memory","row")}
        ${sample.memory?"<p>Pregunta abierta sobre el inicio</p>":""}`)}
      <div class="paper">
        ${region("hero",i?`<small>Conversación reciente</small><h2>Espacio para pensar</h2>`:
          ribbon()+"<h2>¿Qué tienes en mente?</h2>")}
        ${i?region("thread",`<p>¿Cómo volver a una idea sin interrumpir el proceso creativo?</p>
          ${btn("sample:1:resume",sample.resume?"Cerrar hilo":"Retomar conversación","chat","soft")}
          ${sample.resume?"<p>Quiero recordar dónde dejé la pregunta y qué estaba mirando.</p>":""}`):""}
        ${region("input",`<div class="composer"><textarea data-sample="${i}" aria-label="Idea de prueba ${pad(i)}" placeholder="Escribe una idea o pregunta.">${esc(sample.text)}</textarea>
          <div class="line">${btn("sample:"+i+":save","Guardar idea","check","soft")}</div></div>
          ${sample.saved?`<p>${esc(sample.saved)}</p>`:""}`)}
      </div>
      ${region("activity",`<div class="line">${icon("activity")}<b>Actividad</b></div>
        ${i?`<p>Una observación sobre el inicio</p>${btn("sample:1:more",sample.more?"Ocultar":"Consultar","right","soft")}
        ${sample.more?"<p>El acceso a la última idea compite con el área de escritura.</p>":""}`:
        btn("sample:0:more",sample.more?"Sin novedades":"Consultar","right","row")}`)}
    </div></section>`;
}
function noteList() {
  return s.notes.length?`<div class="noteList">${s.notes.map(n=>btn("note:"+n.id,
    `<small>${pad(n.rev)} · ${regions[n.region]}${n.principle?" · "+n.principle:""} · ${n.decision?"Decidida":"Pendiente"}</small>
    <span>${esc(n.text)}</span>`,"","noteRow")).join("")}</div>`:"";
}
function inspection() {
  const r=review();
  return `<div class="line head">
    ${btn("return","Volver","back","soft")}<strong>Pantalla inicial</strong><small>Experimental</small>
    ${tool("simulate","Simular actualización","update")}
    ${btn("news","<span id='updateCount'>"+(s.updates||"")+"</span>","activity",s.updates?"new":"","Ver actualizaciones")}
    ${tool("talk","Mostrar u ocultar conversación","chat")}</div>
    <div class="line toolbar">
      <div class="switch">${[0,1].map(i=>btn("solo:"+i,pad(i),"",!r.both&&r.rev===i?"chosen":"","Propuesta "+pad(i))).join("")}
      ${btn("both","Comparar","compare",r.both?"chosen":"")}</div>
      ${btn("mark",r.marking?"Cancelar":"Anotar","note",r.marking?"primary":"soft")}</div>
    <div class="canvas" id="canvas">
      ${r.marking?'<p class="hint">Elige el elemento que quieres anotar.</p>':""}
      <div class="boards ${r.both?"pair":""}">${(r.both?[0,1]:[r.rev]).map(specimen).join("")}</div>
      ${noteList()}</div>`;
}
const separator = id => `<div class="handle" tabindex="0" role="separator" aria-orientation="vertical" aria-label="${id==="nav"?"Navegación":"Panel lateral"}" data-size="${id}" aria-valuemin="${id==="nav"?180:270}" aria-valuemax="${id==="nav"?420:900}" aria-valuenow="${layout()[id]}"></div>`;
function sizes() {
  const l=layout(), w=$("#workspace");
  w.style.setProperty("--nav",Math.min(l.nav,Math.max(180,innerWidth-670))+"px");
  w.style.setProperty("--side",Math.min(l.side,Math.max(270,innerWidth-(w.classList.contains("noNav")?0:parseInt(w.style.getPropertyValue("--nav")))-335))+"px");
  all(".handle").forEach(h=>h.setAttribute("aria-valuenow",l[h.dataset.size]));
}
function display() {
  const r=review(), l=layout(), w=$("#workspace");
  const compact=narrow.matches;
  const noNav=compact || l.noNav || (medium.matches && mode!=="C");
  let noTalk=l.noTalk, noActivity=l.noActivity;
  if(compact) { noTalk=s.pane==="activity"; noActivity=!noTalk; }
  w.className=[r&&mode==="B"?"dedicated":"",noNav?"noNav":"",noTalk?"noTalk":"",noActivity?"noActivity":"",
    r?"review":"",l.right||r&&mode==="B"?"right":"",r&&mode==="A"?"expand":""].join(" ");
  sizes();
}
function render(focus) {
  document.documentElement.dataset.theme=s.theme;
  document.documentElement.dataset.accent=s.accent;
  trialBar();
  const r=review();
  $("#workspace").innerHTML=`
    <nav aria-label="Navegación">${navigation()}</nav>
    <div class="rail">${tool("menu","Abrir navegación","panel")}${tool("settings","Ajustes","settings")}</div>
    ${separator("nav")}
    <section id="conversation" aria-label="Conversación">${conversation()}</section>
    ${separator("side")}
    <aside id="activity" aria-label="Actividad">${r?inspection():activity()}</aside>
    <div class="reopen">${btn("talk","Conversación","chat","restoreTalk")}${btn("activity",r?"Revisión":"Actividad","activity","restoreActivity")}</div>
    <div class="mobile">${tool("menu","Abrir navegación","panel")}
      ${btn("mobileTalk","Conversación","chat",s.pane==="talk"?"selected":"")}
      ${btn("mobileActivity",r?"Revisión":"Actividad","activity",s.pane==="activity"?"selected":"")}</div>`;
  display();
  const d=draft(), field=$("#idea");
  field.value=d.text;
  field.setSelectionRange(d.start,d.end,d.direction||"none");
  field.scrollTop=d.scroll;
  $("#flow").scrollTop=d.flow??$("#flow").scrollHeight;
  if(r) $("#canvas").scrollTop=r.scroll||0;
  else $(".inbox").scrollTop=s.inbox||0;
  $("nav").scrollTop=layout().navScroll||0;
  if(focus) {
    const target=all(focus).find(node=>node.getClientRects().length);
    if(target?.getClientRects().length) target.focus({preventScroll:true});
    else all("#workspace button").find(node=>node.getClientRects().length)?.focus();
  }
  field.scrollTop=d.scroll;
  save();
}
function remember() {
  const field=$("#idea");
  if($("nav")?.getClientRects().length) layout().navScroll=$("nav").scrollTop;
  if($(".inbox")?.getClientRects().length) s.inbox=$(".inbox").scrollTop;
  if(review() && $("#canvas").getClientRects().length) review().scroll=$("#canvas").scrollTop;
  if(!field?.getClientRects().length) {save(); return;}
  const d=draft();
  Object.assign(d,{text:field.value,start:field.selectionStart,end:field.selectionEnd,
    direction:field.selectionDirection,scroll:field.scrollTop,flow:$("#flow").scrollTop});
  save();
}
function openReview(rev,both=false) {
  const l=structuredClone(s.layout);
  l.noActivity=false;
  l.noTalk=mode==="B";
  if(mode==="B" || (mode==="A" && (both || innerWidth<1250))) l.noNav=true;
  if(mode==="A") l.side=350;
  s.review={rev,both,layout:l};
  s.pane="activity";
  measure("open");
  if(both) measure("compare");
  render('[data-act="return"]');
  $("#activity").classList.add("enter");
}
function discussion() {
  layout().noTalk=false;
  s.pane="talk";
  render("#idea");
}
function annotation(rev,region) {
  const id=rev+"-"+region;
  const scratch=s.samples["note"+id] ||= {};
  modal("Anotar elemento",`<p>Pantalla inicial · ${pad(rev)} · ${regions[region]}</p>
    <form id="annotation" data-id="${id}">
    <select aria-label="Tipo" name="kind">${["Observación","Interpretación","Propuesta"].map(t=>`<option ${scratch.kind===t?"selected":""}>${t}</option>`).join("")}</select>
    <textarea required autofocus name="text" placeholder="¿Qué observas aquí?" aria-label="Anotación">${esc(scratch.text)}</textarea>
    <label>Principio vinculado<select name="principle"><option value="">Ninguno</option>${criteria.map(([code,title])=>
    `<option ${scratch.principle===code?"selected":""} value="${code}">${code} · ${esc(title)}</option>`).join("")}</select></label>
    <button class="primary">Guardar anotación</button></form>`);
}
function noteDialog(n) {
  modal(n.kind,`<small>Pantalla inicial · ${pad(n.rev)} · ${regions[n.region]} ${n.principle||""}</small>
    <blockquote>${esc(n.text)}</blockquote>
    ${btn("discuss:"+n.id,"Discutir en conversación","chat","soft wide")}
    <h3>Decisión humana experimental</h3>
    ${n.decision?`<p>${esc(n.decision)}</p>`:"<p>Pendiente · Solo en esta sesión de prueba</p>"}
    <textarea id="decision" aria-label="Decisión" placeholder="Decisión y motivo…">${esc(n.pending??n.decision)}</textarea>
    <div class="line">${btn("pending:"+n.id,"Dejar pendiente")}${btn("decide:"+n.id,"Registrar","check","primary")}</div>`);
  $("#decision").oninput=e=>{ n.pending=e.target.value; save(); };
}
function settings() {
  const l=layout();
  modal("Ajustes",`<p>${esc(product)} · Tecnología ODGI</p>
    <label>Nombre de la instancia<input id="identity" maxlength="60" value="${esc(s.name)}"></label>
    <div class="line">${btn("theme",s.theme==="light"?"Modo oscuro":"Modo claro","", "soft")}
    ${btn("violet","Morado","","violet")}${btn("pink","Rosa","","pink")}</div>
    <h3>Composición ${review()?"durante la revisión":""}</h3>
    ${mode==="X"?`<p>${review()?"Los cambios de espacio duran hasta volver.":"Preferencias locales de este producto."}</p>
      ${btn("swap",l.right?"Conversación al centro":"Actividad al centro · Conversación a la derecha","compare","row")}
      ${btn("tree",l.tree?"Navegación conceptual":"Árbol de archivos","tree","row")}
      <h3>Orden de Actividad</h3>${l.sections.map((section,i)=>`<div class="line">${({versions:"Propuestas",updates:"Actualizaciones",notes:"Anotaciones"})[section]}
      ${i?tool("move:"+i,"Subir "+section,"up"):""}</div>`).join("")}
      ${btn("reset","Restaurar composición","update","soft wide")}` :
      "<p>Prueba A, B y C antes de personalizar la composición en Libre.</p>"}
    ${btn("close","Listo","check","primary wide")}`);
  $("#identity").oninput=e=>{s.name=e.target.value.trim()||"ODGI DGF"; save();};
}
const fields=["Contexto perdido","Recuperación del borrador y foco","Precisión de la anotación","Legibilidad","Interrupciones","Esfuerzo percibido","Preferencia y motivo","Comentarios"];
function summary(events) {
  const current=events.slice(Math.max(0,events.findLastIndex(e=>e.event==="start")));
  const elapsed=stage=>current.find(e=>e.event===stage)?.ms ?? null;
  return {openMs:elapsed("open"),compareMs:elapsed("compare"),returnMs:elapsed("return"),
    actions:current.filter(e=>["click","resize"].includes(e.event)).length};
}
function survey() {
  const stats=summary(s.events);
  const time=ms=>ms===null?"—":(ms/1000).toFixed(1)+" s";
  modal("Evaluar · "+mode,`<p>${names[mode]} · Datos locales</p>
    <label class="line"><input type="checkbox" id="measure" ${s.measure?"checked":""}> Medir acciones y tiempos</label>
    <p>Registra botones, ajustes de ancho, cambios de etapa, ancho y milisegundos desde la activación. Sin texto de trabajo ni audio.</p>
    ${s.events.length?`<p>Última medición · Abrir ${time(stats.openMs)} · Comparar ${time(stats.compareMs)} · ${stats.actions} acciones</p><details><summary>Ver registro</summary><pre>${esc(s.events.map(e=>e.ms+" ms · "+e.event+" · "+e.width+" px").join("\n"))}</pre></details>`:""}
    ${fields.map((label,i)=>`<label>${label}<textarea rows="2" data-field="${i}">${esc(s.survey[label])}</textarea></label>`).join("")}
    <p>La exportación incluye estos comentarios y registros de todas las composiciones del producto.</p>
    ${btn("export","Exportar JSON","export","soft wide")}${btn("done","Finalizar prueba","check","primary wide")}`);
  $("#measure").onchange=e=>{
    s.measure=e.target.checked;
    if(s.measure) {s.epoch=Date.now();measure("start");}
    save();
  };
}
function download() {
  const results=Object.keys(names).map(m=>{
    const {events=[],survey={},done=false}=saved(m);
    return {mode:m,events,survey,done,lastMeasurement:events.length?summary(events):null};
  });
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([JSON.stringify({product,results},null,2)],{type:"application/json"}));
  a.download="evaluacion-odgi.json"; a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),2000);
}
async function documentView(i) {
  const labels=groups.flatMap(g=>g[1]);
  const content=[
    criteria.map(([code,title])=>code+" · "+title).join("\n\n"),
    "Conservar la intención, la revisión y el lugar de lectura al comparar. El árbol de archivos es opcional.",
    "Candidatos · Expandir Actividad, dedicar la superficie o conservar la división. La elección sigue abierta.",
    "Candidatos · Tipografía del sistema, superficie neutra y acentos ajustables.",
    "Candidato · El anclaje de una anotación conserva artefacto, revisión y elemento.",
    "Compara las propuestas, anota un elemento y vuelve a la idea. Registra cualquier pérdida de contexto en Evaluar.",
    "Consultando fuentes autorizadas…",
    "Candidato · Recuperar el estado y la justificación junto con la fuente podría ayudar a cuestionar aprobaciones erróneas. Una sola observación. Falta comparar con Markdown sin índice."
  ];
  modal(labels[i],`<p>${esc(content[i])}</p>${[2,5].includes(i)?btn("open:0","Pantalla inicial · 01","right","soft"):""}`);
  if(i!==6) return;
  const current=$("#dialogTitle");
  const memory=await api("resume");
  if(current!==$("#dialogTitle") || !dialog.open) return;
  modal(labels[i],memory.offline?"<p>Sin perfil. Consulta los documentos agrupados.</p>":
    memory.records.map(row=>`<details><summary>${esc(row.id)} · ${esc(row.status)}</summary>
    <p>${esc(row.fields.text)}</p><small>${esc(row.source)} · ${row.fields.lines.join("–")}</small></details>`).join(""));
}
async function send() {
  const d=draft(), model=$("#model").value;
  if(!d.text.trim() && (!d.files.length || model)) return $("#idea").focus();
  if(model && !confirm("Enviar solo este mensaje a Ollama local ("+model+") para recibir una sugerencia. ¿Continuar?")) return;
  const list=s.messages[slot()] ||= [];
  const message={text:d.text,files:d.files,author:"Tú"};
  list.push(message);
  delete s.drafts[slot()];
  render("#idea");
  if(!model) return;
  const reply=await api("ask",{model,text:message.text});
  list.push({text:reply.answer,author:"Sugerencia · "+model});
  save();
  if(list===s.messages[slot()] && !dialog.open) {
    const item=document.createElement("article");
    item.innerHTML=`<small>Sugerencia · ${esc(model)}</small><p>${esc(reply.answer)}</p>`;
    $(".history")?.append(item);
  }
}
function update() {
  s.updates++;
  measure("update");
  save();
  const count=$("#updateCount");
  if(count) {count.textContent=s.updates;count.parentElement.classList.add("new");}
  feedback("Actualización simulada · Hay comentarios sobre la propuesta 02.");
}
function resize(id,delta) {
  const l=layout();
  l[id]=Math.max(id==="nav"?180:270,Math.min(id==="nav"?420:900,l[id]+delta));
  sizes(); save();
}
document.addEventListener("pointerdown",e=>{
  const h=e.target.closest(".handle");
  if(!h) return;
  h.setPointerCapture(e.pointerId);
  let x=e.clientX;
  h.onpointermove=ev=>{
    resize(h.dataset.size,(ev.clientX-x)*(h.dataset.size==="nav" || $("#workspace").classList.contains("expand")?1:-1));
    x=ev.clientX;
  };
  h.onlostpointercapture=()=>{h.onpointermove=null;measure("resize");save();};
});
document.addEventListener("keydown",e=>{
  const h=e.target.closest(".handle");
  if(h && ["ArrowLeft","ArrowRight"].includes(e.key)) {
    e.preventDefault();
    resize(h.dataset.size,(e.key==="ArrowRight"?20:-20)*(h.dataset.size==="nav" || $("#workspace").classList.contains("expand")?1:-1));
    measure("resize");save();
  }
  if(e.target.id==="idea" && (e.ctrlKey||e.metaKey) && e.key==="Enter") {
    e.preventDefault(); $("#conversation [data-act=send]").click();
  }
});
document.addEventListener("input",e=>{
  const el=e.target;
  if(el.id==="idea") {remember();return;}
  if(el.dataset.sample) s.samples[el.dataset.sample].text=el.value;
  if(el.dataset.field) s.survey[fields[el.dataset.field]]=el.value;
  if(el.form?.id==="annotation") s.samples["note"+el.form.dataset.id]=Object.fromEntries(new FormData(el.form));
  save();
});
document.addEventListener("selectionchange",()=>{if(document.activeElement?.id==="idea") remember();});
window.addEventListener("pagehide",remember);
window.addEventListener("resize",()=>{if(setup)display();});
dialog.addEventListener("submit",e=>{
  e.preventDefault();
  const form=e.target;
  const [rev,region]=form.dataset.id.split("-");
  const n={...Object.fromEntries(new FormData(form)),id:crypto.randomUUID(),artifact:"Pantalla inicial",rev:+rev,region};
  if(!n.text.trim()) return;
  delete s.samples["note"+form.dataset.id];
  s.notes.push(n);
  Object.assign(review(),{marking:false,note:n.id,rev:n.rev});
  measure("click");measure("annotate");
  render(); noteDialog(n);
});
async function act(code,el) {
  const [a,b,c]=code.split(":"), r=review(), l=layout();
  const n=s.notes.find(item=>item.id===b);
  if(a==="mode") return go(b);
  if(a==="free") {
    const left=["A","B","C"].filter(m=>!saved(m).done);
    if(!left.length) return go("X");
    return modal("Exploración libre","<p>Primero termina la comparación controlada. Marca cada sesión con Evaluar → Finalizar prueba.</p><p>Pendientes · "+left.join(", ")+"</p>");
  }
  if(a==="survey") return survey();
  if(a==="export") return download();
  if(a==="settings") return settings();
  if(a==="product") return modal("Producto",["ODGI Workspace","Espacio de prueba"].map((name,i)=>
    btn("switch:"+i,name,Number(other)===i?"check":"layers","row")).join(""));
  if(a==="switch") return go(mode,!!Number(b));
  if(a==="base") return modal("Base DGF · v0.1",
    "<p>Las ocho colecciones comienzan vacías al adoptar el marco.</p>"+
    groups.flatMap(g=>g[1]).map((name,i)=>btn("doc:"+i,name,"file","row")).join(""));
  if(a==="doc") return documentView(+b);
  if(a==="attach") return modal("Adjuntar referencia",`<p>Se guarda el nombre de la referencia. El archivo permanece en tu dispositivo.</p>
    <input type="file" id="attachment" multiple>${other?"":btn("reference","Principios del Workspace","file","row")}`);
  if(a==="pin") return annotation(+b,c);
  if(a==="note") return noteDialog(n);
  if(a==="send") return send();
  if(a==="mic") {
    if(!setup.speech) return feedback("Configura Whisper local para dictar.");
    if($("#idea + [role=status]")) return DGF.stop();
    $("#idea").focus();return DGF.start($("#idea"));
  }
  if(a==="simulate") {
    if(dialog.open) dialog.close();
    feedback("Actualización programada en 3 segundos.");
    return setTimeout(update,3000);
  }
  if(a==="news") return modal("Actualizaciones",s.updates?
    "<p>Simulación · Se ha sugerido reducir el peso del hilo reciente en la propuesta 02. La propuesta sigue intacta.</p>"+btn("solo:1","Inspeccionar propuesta 02","right","soft"):
    "<p>Sin novedades</p>"+btn("simulate","Simular actualización","update","soft"));
  if(["swap","move","theme","pink","violet","reset","tree"].includes(a)) {
    const inSettings=dialog.open && $("#identity");
    if(a==="swap") l.right=!l.right;
    if(a==="tree") l.tree=!l.tree;
    if(a==="move") l.sections.splice(+b-1,0,l.sections.splice(+b,1)[0]);
    if(a==="theme") s.theme=s.theme==="light"?"dark":"light";
    if(["pink","violet"].includes(a)) s.accent=a;
    if(a==="reset") (r||s).layout=defaults();
    render();
    if(inSettings) {
      settings();
      (dialog.querySelector('[data-act="'+code+'"]') || $("#dialogTitle + button"))?.focus();
    }
    else if(dialog.open) modal("Navegación",navigation());
    return;
  }
  const fromSettings=dialog.open && $("#identity");
  if(dialog.open) dialog.close();
  switch(a) {
    case "close":
      if(fromSettings) render('[data-act="settings"]');
      return;
    case "done": s.done=true;measure("finish");s.measure=false;break;
    case "menu":
      if(narrow.matches || medium.matches && mode!=="C" || r&&mode==="B") return modal("Navegación",navigation());
      l.noNav=false;if(r)r.navChosen=true;break;
    case "nav": l.noNav=true;break;
    case "thread":
      s.thread=+b;s.pane="talk";s.layout.noTalk=false;delete s.review;return render("#idea");
    case "reference":draft().files.push("Principios del Workspace");return render("#idea");
    case "remove":draft().files.splice(+b,1);return render("#idea");
    case "mobileTalk":s.pane="talk";return render("#idea");
    case "mobileActivity":s.pane="activity";break;
    case "talk":
      if(narrow.matches) {s.pane=s.pane==="talk"?"activity":"talk";break;}
      l.noTalk=!l.noTalk;l.noActivity=false;break;
    case "activity":l.noActivity=!l.noActivity;l.noTalk=false;break;
    case "open":return openReview(+b);
    case "compare":return openReview(0,true);
    case "return":
      delete s.review;s.pane="talk";
      measure("return");
      render(s.layout.noTalk&&!narrow.matches?'[data-act="open:0"]':"#idea");
      measure(document.activeElement===$("#idea")?"focus-restored":"focus-missing");save();return;
    case "solo":
      if(!r) return openReview(+b);
      r.both=false;r.rev=+b;r.marking=false;
      if(activeNote()?.rev!==r.rev) delete r.note;
      measure("sequential");break;
    case "both":
      r.both=true;
      if(mode==="A" && !r.navChosen) l.noNav=true;
      measure("compare");break;
    case "mark":r.marking=!r.marking;break;
    case "sample":
      if(c==="save") s.samples[b].saved=s.samples[b].text;
      else s.samples[b][c]=!s.samples[b][c];
      break;
    case "discuss":
      if(!r) openReview(n.rev);
      Object.assign(review(),{rev:n.rev,note:n.id,marking:false});
      measure("discuss");return discussion();
    case "pending":case "decide":
      n.decision=a==="decide"?$("#decision").value.trim():"";
      if(a==="decide"&&!n.decision) return noteDialog(n);
      measure(a);break;
    default:return;
  }
  render();
  const back=all("button").find(button=>button.dataset.act===code && button.getClientRects().length);
  (back || (review()? $('[data-act="return"]'):$("#idea")))?.focus({preventScroll:true});
}
document.addEventListener("change",e=>{
  if(e.target.id!=="attachment") return;
  draft().files.push(...Array.from(e.target.files,f=>f.name));
  dialog.close();render("#idea");
});
document.addEventListener("mousedown",e=>{
  if(e.target.closest("[data-act=mic]")) e.preventDefault();
});
document.addEventListener("click",e=>{
  const el=e.target.closest("[data-act]");
  if(!el) return;
  remember();
  if(storageFull && !["export","survey","close"].includes(el.dataset.act)) return;
  if(!el.closest("#trial") && !(dialog.open && $("#measure"))) { measure("click");save(); }
  act(el.dataset.act,el).catch(err=>feedback(err.message));
});
async function init() {
  setup=await api("setup");
  criteria=[...setup.principles.matchAll(/\*\*(P0\d) · (.*?)\*\*/g)].map(m=>m.slice(1));
  if(setup.speech) {
    try { DGF.configure(await api("interaction")); }
    catch { setup.speech=false; feedback("Dictado no disponible. Puedes seguir escribiendo."); }
  }
  render();
}
init().catch(err=>feedback(err.message));
