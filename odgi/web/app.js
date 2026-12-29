"use strict";
// English copy stays here. Action keys are stable across translations.
const $ = s => document.querySelector(s);
const page = $("#page"), dialog = $("dialog"), content = $("#content");
const fragment = location.hash.slice(1);
const key = /^[a-f0-9]{64}$/.test(fragment) ? fragment : sessionStorage.getItem("session");
if (location.hash) {
  if(key)sessionStorage.setItem("session", key);
  history.replaceState(null, "", "/");
}
const titles = {practice:"Start or resume",sources:"Sources",home:"Overview", decisions:"Decisions", docs:"Governance", history:"Evidence & history",
                advice:"Advisers", exchange:"Exchange", settings:"Settings"};
const glyphs = {
  sources:"M2 6h7l2 2h11v12H2z M2 6V4h7l2 2h10v2",
  practice:"M4 19l1-5L17 2l4 4L9 18z M3 22h18",
  home:"M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  decisions:"M5 3h14v18H5z M9 8h6 M9 12h6 M9 16h3",
  docs:"M12 6Q6 3 2 5v14q4-2 10 1 6-3 10-1V5q-4-2-10 1v14",
  history:"M3 11a9 9 0 1 1 2 7 M3 5v6h6 M12 7v5l4 2",
  advice:"M3 4h18v13H10l-6 4v-4H3z M8 9h8 M8 12h4",
  exchange:"M3 7h17l-4-4 M21 17H4l4 4",
  settings:"M3 7h5m5 0h8M3 17h9m5 0h4M8 7a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0 M12 17a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0",
  refresh:"M20 11a8 8 0 1 0-1 6 M20 5v6h-6", plus:"M12 4v16M4 12h16"
};
const icon = name => '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.7"><path d="'+glyphs[name]+'"/></svg>';
const esc = v => String(v ?? "").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#39;");
const btn = (text,act,id="",cls="") => '<button type="button" class="'+cls+'" data-act="'+act+'" data-id="'+esc(id)+'">'+text+'</button>';
const link = (text,act,id) => btn(text,act,id,"link");
const primary = text => '<button class="primary" type="submit">'+text+'</button>';
const field = (label,name,val="",hint="",optional=false) => '<label>'+label+'<input name="'+name+'" value="'+esc(val)+'" '+(optional?"":"required")+'>'+(hint?'<small>'+hint+'</small>':"")+'</label>';
const area = (label,name,val="",optional=false) => '<label>'+label+'<textarea name="'+name+'" '+(optional?"":"required")+'>'+esc(val)+'</textarea></label>';
const check = (name,label,required=true) => '<label><input type="checkbox" name="'+name+'" '+(required?"required":"")+'>'+label+'</label>';
const ack = label => check("ack",label);
const select = (label,name,items,current) => '<label>'+label+'<select required name="'+name+'">'+items.map(([k,v])=>'<option value="'+esc(k)+'" '+(k===current?"selected":"")+'>'+esc(v)+'</option>').join("")+'</select></label>';
const form = (act,html,cta) => '<form data-form="'+act+'">'+html+primary(cta)+'</form>';
function planSummary(r){
  return '<p>Project <b>'+esc(r.project)+'</b> in <code>'+esc(r.root)+'</code></p>'+
    Object.entries(r.documents).map(([path,v])=>'<div class="row"><span>'+esc(path)+'</span><b>'+esc(typeof v==="string"?v:"Create")+'</b></div>').join("")+
    '<p>ODGI keeps decisions under your account, outside this folder. It creates a project marker here.</p>'+
    detail("Full plan, paths and initial text",pretty(r));
}
function disclosure(r){
  const d=r.preview, item=d.view.entries[0];
  return '<p class="kicker">'+esc(d.source)+' → '+esc(d.audience)+'</p><p>Purpose · '+esc(d.purpose)+'</p>'+
    '<h3>'+esc(item.text)+'</h3><p>'+esc(item.basis)+'</p>'+
    '<p>Includes source, scope, recipient, purpose, standing and snapshot identifiers. Evidence files and objections stay here. Downloaded copies cannot be recalled.</p>'+
    detail("Exact snapshot and SHA-256",pretty(d)+"<code>"+esc(r.authorize)+"</code>");
}
const pretty = v => '<pre>'+esc(JSON.stringify(v,null,2))+'</pre>';
const heading = (title,extra="") => '<div class="heading"><h1>'+esc(title)+'</h1>'+extra+'</div>';
const detail = (title,text) => '<details><summary>'+title+'</summary>'+text+'</details>';
const lookup = id => data.decisions.find(d => d.id===id);
const newIdea = btn(icon("plus")+"New proposal","new","","primary");
const reason = d => '<p class="lead">'+esc(d.reason)+'</p>';
const status = d => d.holds.length?"On hold":d.renewal_required?"Review again":d.standing==="open"?"Open proposal":"Confirmed";
const entry = d => '<button class="entry" data-act="decision" data-id="'+esc(d.id)+'"><span class="row"><span class="state '+(d.holds.length||d.renewal_required?"warn":"")+'">'+status(d)+'</span><span class="arrow" aria-hidden="true">↗</span></span><b>'+esc(d.choice)+'</b><small>'+esc(d.principle)+'</small></button>';
const decisions = list => list.map(entry).join("") || '<p class="dim">No decisions here yet. Start with an idea and why it matters.</p>';
let data, route="home", current="", doc, selected, preview, serial=0, generation=0, dirty=false;
const blocked = () => data.decisions.filter(d=>d.holds.length||d.renewal_required);
function warning(){
  const items=blocked();
  return items.length?'<div class="warning"><strong>Confirmation and export paused across this project</strong><br>'+items.map(d=>link(esc(d.id)+" · "+status(d),"decision",d.id)).join(" ")+'</div>':"";
}
async function api(action, args={}){
  const res=await fetch("/api",{method:"POST",keepalive:action==="voice" && args.op==="end",headers:{"Content-Type":"application/json","X-Session":key||""},body:JSON.stringify({...args,action})});
  const result=await res.json();
  if(!res.ok) throw Error(result.error||"This private session has ended. Reopen ODGI from your project.");
  return result;
}
function feedback(message="",fail=false){
  const box=dialog.open?$("#error"):$("#feedback");
  box.className=fail?"fail":"";
  box.textContent=message;
  if(message) box.scrollIntoView({block:"nearest"});
}
function modal(title,body){
  content.innerHTML='<h2 id="dialog-title" tabindex="-1">'+title+'</h2>'+body;
  $("#error").textContent="";
  if(!dialog.open) dialog.showModal();
  $("#dialog-title").focus();
}
function close(){
  generation++;
  preview=null;
  dialog.close();
  content.replaceChildren();
  clearReview();
}
function download(name,body){
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([body],{type:"application/octet-stream"}));
  a.download=name;
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),5000);
}
function quality(){
  const p=data.product;
  const text={pass:"Check passed",fail:"Check failed",indeterminate:"Observation unavailable",unconfigured:"No check configured"};
  return '<section><h2>Product quality</h2><p class="state '+(["fail","indeterminate"].includes(p.finding)?"warn":"")+'">'+text[p.finding]+'</p>'+
   (p.file?'<p>Expected “'+esc(p.expected)+'” in <code>'+esc(p.file)+'</code></p>':'<p class="dim">A file check can show if the product still meets a promise.</p>')+
   link("Inspect evidence","history")+'</section>';
}
function home(){
  const open=data.decisions.filter(d=>d.standing==="open");
  const confirmed=data.decisions.filter(d=>d.standing==="decided");
  return heading("Overview",newIdea)+'<p class="lead">'+esc(data.purpose||"Start with the purpose of this project. Map or create Purpose.md in Governance.")+'</p>'+warning()+
   '<div class="columns"><div><section><div class="heading"><h2>Awaiting your review</h2>'+link("All decisions","decisions")+'</div>'+
   (open.length?decisions(open.slice(0,5)):'<p>No open proposals. You can still question a confirmed decision.</p>')+'</section>'+
   (confirmed.length?'<section><h2>Confirmed decisions</h2>'+decisions(confirmed.slice(0,4))+'</section>':"")+
   '</div><aside><section><h2>Objections</h2>'+(data.decisions.some(d=>d.holds.length)?data.decisions.filter(d=>d.holds.length).map(d=>link(esc(d.holds[0]),"decision",d.id)).join(""):'<p>No unresolved objections.</p>')+
   '<p class="dim">Anyone affected can question a decision. A protected objection pauses confirmation for everyone here.</p></section>'+quality()+
   '<section><h2>Project documents</h2>'+data.documents.slice(0,3).map(name=>link(esc(name),"document",name)).join("<br>")+'<br>'+link("Browse governance","docs")+'</section></aside></div>';
}
function files(d){
  return Object.entries(d.current).map(([path,hash])=>{
    const attached=Object.hasOwn(d.evidence,path);
    const state=!hash?"Unavailable":attached&&d.evidence[path]!==hash?"Changed · attach again":attached?"Matches attachment":"Current principle";
    return '<div class="event"><b>'+esc(path)+'</b><br><span>'+esc(state)+'</span>'+(data.documents.includes(path)?link("Open","document",path):"")+
      (attached&&hash?link("Inspect file","inspect",JSON.stringify([d.id,path,hash])):"")+
      detail("File fingerprints",pretty({current:hash,attached:d.evidence[path]}))+'</div>';
  }).join("");
}
function timeline(events){
  return events.map((e,i)=>'<div class="event"><span class="kicker">'+(i+1)+' · '+esc(e.action)+'</span> '+(lookup(e.id)?link(esc(e.id),"decision",e.id):esc(e.id))+
    '<p>'+esc(e.choice||e.objection||e.disposition||e.file||"Renewal policy enabled")+'</p>'+(e.reason?'<p>'+esc(e.reason)+'</p>':"")+detail("Event record",pretty(e))+'</div>').join("")||"<p>Your journal will begin with the first proposal.</p>";
}
function decision(){
  const d=lookup(current);
  if(isFoundation(d))return reviewPage(d);
  return foundationContext(d)+link("← All decisions","decisions")+'<p class="kicker">'+esc(d.id)+' · '+status(d)+'</p>'+heading(d.choice)+reason(d)+warning()+
    '<div class="columns"><div><section><h2>Human review</h2>'+d.holds.map(h=>'<p class="warning">'+esc(h)+'</p>').join("")+
    '<div class="actions">'+btn("Raise objection","challenge","","danger")+btn("Revise proposal","revise")+
    (d.holds.length?btn("Record disposition","resolve"):d.renewal_required?btn("Record renewed review","renew"):"")+
    (d.standing==="open"?(data.paused?btn("Review pause","commit"):btn("Review & confirm","commit","","primary")):"")+'</div>'+
    '<p class="dim">A disposition records outside review. Only a separate human confirmation decides the proposal.</p>'+
    (d.standing==="open"&&!data.advice_paused?link("Ask for a second opinion","ask",d.id):"")+'</section><section><h2>Decision history</h2>'+timeline(data.events.filter(e=>e.id===d.id))+'</section></div>'+
    '<aside><section><h2>Principle & evidence</h2>'+files(d)+btn("Attach evidence","attach")+'</section>'+quality()+'</aside></div>';
}
function docs(){
  return heading("Governance",btn("Add document","addDoc","","primary"))+'<p class="lead">Use your own Markdown files. A document can guide several decisions.</p>'+
    (data.documents.map(name=>'<button class="entry" data-act="document" data-id="'+esc(name)+'"><b>'+esc(name)+'</b><small>'+data.decisions.filter(d=>d.principle===name).length+' linked decisions</small></button>').join("")||"<p>Map a principle before creating your first proposal.</p>");
}
function editor(){
  const links=[];
  for(const match of doc.text.matchAll(/\[([^\]]+)\]\(([^)]+)\)/g)){
    try{
      const target=new URL(match[2],new URL(doc.path,location.origin));
      const name=decodeURIComponent(target.pathname.slice(1));
      if(target.origin===location.origin&&data.documents.includes(name))links.push(link(esc(match[1]),"document",name));
    }catch{}
  }
  return link("← Governance","docs")+heading(doc.path)+
   '<form data-form="save"><label>Markdown<textarea name="text" class="editor">'+esc(doc.text)+'</textarea></label>'+
   '<p class="dim">Saving replaces this file in your project. An external edit will block the save. Keep a backup.</p>'+
   ack("I reviewed the replacement text.")+primary("Save document")+'</form><p role="status" id="change"></p>'+
   (links.length?"<h2>Related documents</h2>"+links.join(" "):"")+
   '<h2>Linked decisions</h2>' +decisions(data.decisions.filter(d=>d.principle===doc.path));
}
function historyView(){
  return heading("Evidence & history",btn("Download private journal","journal"))+
    detail("Configure a product check",form("rule",field("Observation file","file",data.product.file)+field("Expected text","expected",data.product.expected)+
      ack("Replace the project-wide check. A failed or missing observation blocks confirmation."),"Save check"))+
    '<div class="columns"><section><h2>Local journal</h2><p class="dim">In recording order. The private download includes reasons and objections.</p>'+timeline(data.events)+'</section><aside>'+quality()+
    '<section><h2>Evidence files</h2>'+data.decisions.filter(d=>Object.keys(d.evidence).length).map(d=>link(esc(d.id),"decision",d.id)+files(d)).join("")+
    '<p>Attach a project file from a decision. Check its meaning separately from its fingerprint.</p></section></aside></div>';
}
function advisers(){
  const a=data.adviser, cfg=a.configured, choices=data.decisions.filter(d=>d.standing==="open");
  if(selected&&!choices.some(d=>d.id===selected)) {
    selected="";
    return heading("Advisers")+"<p>The selected proposal closed. Refresh to choose another.</p>";
  }
  return heading("Advisers")+'<p class="lead">Write your own question. Only the text you choose goes to the adviser. Suggestions cannot change a decision.</p>'+warning()+
    '<div class="columns"><section><h2>Second opinion</h2>'+
    (data.advice_paused?"<p>Resolve the objections before requesting advice.</p>":cfg&&choices.length?form("prepare",select("Open proposal","id",choices.map(d=>[d.id,d.choice]),selected)+area("Question","question")+link("Request an objection","flow-prompt","What is the strongest objection to this idea? ")+link("Request an alternative","flow-prompt","What alternative would protect the same outcome? "),"Preview request"):
    '<p>'+(cfg?"Open a proposal first.":"Advice is off. You can make every decision without it.")+'</p>')+
    '<p>Last exposure · '+esc(a.last_exposure)+'<br>Turn · '+esc(a.turn||"none")+'</p>'+
    (a.turn?btn("Cancel active request","cancel"):"")+'</section><aside><section><h2>Provider</h2>'+
    (cfg?pretty(cfg):"")+form("configure",select("Local adviser","provider",[["off","Off"],["fiction","Scripted example"],["ollama","Ollama on this Mac or PC"]],cfg?.provider)+
    field("Installed Ollama model","model",cfg?.model||"","Use an exact local identifier. No downloads.",true)+check("direct","Request direct answers (Ollama)",false),"Replace settings")+
    '<p class="dim">Ollama uses 127.0.0.1:11434/api/generate. Verify the model and operator. Replacing settings closes the current turn.</p></section></aside></div>';
}
function exchange(){
  return heading("Knowledge exchange")+'<p class="lead">Share one confirmed choice and its reason. Received history never grants local authority.</p>'+warning()+
   '<div class="columns"><section><h2>Send a copy</h2>'+
   (data.decisions.some(d=>d.standing==="decided")?form("preview",select("Confirmed decision","id",data.decisions.filter(d=>d.standing==="decided").map(d=>[d.id,d.choice]))+
    field("Recipient project ID","audience")+field("Purpose","purpose"),"Preview disclosure"):"<p>Only confirmed decisions can be shared.</p>")+
    '<p class="dim">You deliver the downloaded file separately. Earlier copies cannot be recalled.</p></section>'+
    '<aside><section><h2>Receive or withdraw</h2>'+form("receive",select("Action","operation",[["import","Import history"],["read","Read again"],["withdraw","Record withdrawal"]])+
    '<label>Snapshot file<input name="file" type="file" required></label>'+field("Verified source ID","source")+field("Agreed purpose","purpose")+
    field("SHA-256 from a trusted channel","hash")+
    ack("For import or read, I verified current permission, recipient, standing, rights and dependencies. Withdrawal blocks this received lineage here.") ,"Import history")+'</section></aside></div>';
}
function settings(){
  return heading("Settings")+'<div class="slim"><h2>Local custody</h2><p>Back up this folder, including its hidden .odgi marker, with your private custody records.</p><pre>'+esc(data.root)+'\n'+esc(data.custody)+'</pre>'+
  '<p>Restore both in place. If either is missing, stop and verify your backup. Moving or copying a folder does not transfer authority. Processes under this account can act as you.</p>'+
  '<h2>Independent review</h2><p>'+(data.strict?"Changed review inputs require renewed review across this project.":"Standard policy. Changes after resolving an objection can proceed without renewed independent review. A permanent upgrade is available via odgi review-policy --require-renewal.")+'</p>'+
  '<h2>Privacy</h2><p>Close the browser and stop the local process with Control+C when finished. Keep session links and downloads private.</p>'+
  link("Provider settings","advice")+link("Document locations","docs")+'</div>';
}
function setup(){
  return heading("Create your workspace")+'<div class="slim"><p class="lead">Keep decisions and evidence with the project you own.</p><p>Selected folder</p><pre>'+esc(data.root)+'</pre>'+
    form("plan",data.setup==="resume"?"<p>Setup stopped early. Review the saved plan and resume without replacing edits.</p>":
    field("Project ID","name","","Lowercase letters, digits and hyphens, such as type-studio.")+
    '<label><input type="checkbox" name="templates" checked>Create starter documents</label>'+
    area("Purpose for the starter files","purpose","",true)+
    area("Existing Markdown paths, one per line","paths","",true)+'<p>Use paths within this project. Existing files keep their contents. Nothing is committed or sent.</p>',"Preview setup")+'</div>';
}
const views={practice,sources:sourcePage,home,decisions:()=>heading("Decisions",newIdea)+warning()+decisions(data.decisions),
  docs,history:historyView,advice:advisers,exchange,settings,document:editor,decision};
async function show(next=route,id=current,message=""){
  if(dirty&&!confirm("Discard the unsaved draft?")) return;
  const ticket=++serial;
  const state=await api("state");
  const file=next==="document"?await api("open",{path:id}):null;
  if(ticket!==serial)return;
  if(ticket===1 && state.foundation && (state.foundation.original!==null || Object.keys(state.foundation.notes).length)) next="practice";
  if(ticket===1 && state.sources?.items.length && next==="home")next="sources";
  data=state; route=next; current=id; doc=file;dirty=false;
  $("#project").textContent=data.setup?"New project":route==="practice"?data.root.split("/").pop():data.name;
  const active=route==="document"?"docs":route==="decision"?"decisions":route;
  $("#nav").innerHTML=data.setup?"":Object.entries(titles).map(([k,v])=>btn(icon(k)+v,k)).join("");
  $("#nav [data-act="+active+"]")?.setAttribute("aria-current","page");
  $("#nav").classList.remove("shown");
  $("#menu").setAttribute("aria-expanded","false");
  const quiet=route==="sources" || route==="practice" || !!data.setup || (route==="decision" && isFoundation(lookup(current)));
  document.body.classList.toggle("quiet",quiet);
  page.innerHTML=data.setup?(data.setup==="resume"?setup():begin()):views[route]();
  document.title=(titles[active]||"Workspace")+" · ODGI";
  if(file)$(".editor").value=file.text;
  if($('[name="direct"]'))$('[name="direct"]').checked=!!data.adviser.configured?.direct;
  if(ticket>1)page.focus({preventScroll:true});
  window.scrollTo(0,0);
  feedback(message);
}
function proposal(revising,source){
  if(!data.documents.length) return modal("Start with a principle","<p>Create or map a Markdown document before proposing a change.</p>"+btn("Add document","addDoc"));
  const d=revising?lookup(current):null;
  modal(revising?"Revise proposal":"New proposal",form(revising?"revise":"add",
    area("What would you change?","choice",d?.choice)+area("Why? Include alternatives you considered.","reason",d?.reason)+
    (d?"<p>Revising reopens the decision and keeps every objection.</p>":
    detail("Advanced · document and ID",select("Governing document","principle",data.documents.map(p=>[p,p]),source||data.documents.find(p=>/principle/i.test(p)))+
    field("Short ID","id",suggestId(),"Use a unique lowercase name without spaces."))),revising?"Reopen with changes":"Save proposal"));
}
function review(action){
  const d=lookup(current), commit=action==="commit";
  if(commit && data.paused)return modal("Confirmation paused",warning()+"<p>Open the listed decision to inspect the objection or the required review.</p>");
  if(commit && isFoundation(d) && !eligible(isFoundation(d)))return modal("Review changes",foundationContext(d)+"<p>Restore the original proposal and its confirmed parent, or start a new draft.</p>");
  modal(commit?"Confirm this decision?":"Record independent review",warning()+
    foundationContext(d)+'<h3>'+esc(d.choice)+'</h3>'+reason(d)+(isFoundation(d)?detail("Advanced · files and evidence",files(d)):files(d))+
    '<p>Product check · '+esc(d.product.finding)+'</p>'+detail("Observation and fingerprint",pretty(d.product))+
    d.holds.map(h=>'<p class="warning">'+esc(h)+'</p>').join("")+
    form(action,commit?ack("I have authority, reviewed the evidence or value basis and alternatives, and take responsibility for this decision."):
    area("Independent disposition","disposition")+ack("I verified an independent human review of all concerns, repairs, consent and authority. This does not confirm the proposal."),
    commit?"Confirm decision":"Record review"));
}
async function cancel(){
  generation++;
  const research=preview?.selection;
  const result=await api("cancel");
  close();
  await show(research?"sources":"advice","","Request cancelled. Prior exposure: "+result.last_exposure+". Processing may continue.");
}
async function act(action,id){
  if(action.startsWith("src-"))return sourceAction(action.slice(4),id);
  if(dialog.open && !["cancel","reject","redirect"].includes(action)) close();
  if(action==="practice"){startRoute="";stage="desk";}
  if(Object.hasOwn(titles,action)||action==="document"||action==="decision") return show(action,id);
  if(action.startsWith("flow-"))return flowAction(action.slice(5),id);
  if(action==="new"||action==="revise") return proposal(action==="revise",id);
  if(["resolve","renew","commit"].includes(action)) return review(action);
  if(action==="inspect"){
    const [decision,path,hash]=JSON.parse(id);
    const result=await api("inspect",{id:decision,path,hash});
    return modal("Evidence · "+esc(path),"<pre>"+esc(result.text)+"</pre>");
  }
  if(action==="addDoc")return modal("Add document",form("map",field("Existing Markdown path","path"),"Map existing file")+
    form("create",field("New Markdown path","path","","For example, governance/Principles.md")+area("Document text","text"),"Create file"));
  if(action==="challenge")return modal("Raise a protected objection",form(action,area("What needs independent review?","objection")+
    "<p>Record only safe details. This reopens the decision and pauses confirmation, export and advice across this project.</p>","Raise objection"));
  if(action==="attach")return modal("Attach current evidence",form(action,field("Project file path","file","","Check the file first. Attaching again replaces the recorded fingerprint.") ,"Attach file"));
  if(action==="ask"){selected=id;return show("advice");}
  if(action==="journal")return download("private-journal.md",await api("journal"));
  if(action==="cancel")return cancel();
  if(action==="reject"||action==="redirect"){
    const target=preview.id;
    close();
    await show("decision",target,"Advice discarded. Nothing changed.");
    if(action==="redirect"){
      if(isFoundation(lookup(target)))return flowAction("fork",target);
      proposal(true);
    }
  }
}
async function submit(f){
  const a=f.dataset.form, args=Object.fromEntries(new FormData(f));
  for(const box of f.querySelectorAll('[type="checkbox"]'))args[box.name]=box.checked;
  if(f.elements.ack)f.elements.ack.checked=false;
  if(a.startsWith("src-"))return sourceSubmit(a.slice(4),args,f);
  if(a.startsWith("flow-"))return flowSubmit(a.slice(5),args);
  if(a==="plan"){
    const result=await api(a,args);
    preview={...args,proof:result.proof};
    return modal("Review setup",planSummary(result.report)+form("apply",ack("Create missing files and private custody in these locations."),"Apply setup"));
  }
  if(a==="apply"){
    await api(a,{...preview,...args});close();return show(startRoute==="Discovery"?"sources":startRoute?"practice":"home","","Workspace ready.");
  }
  if(a==="save"){
    await api(a,{...args,path:doc.path,hash:doc.hash}); dirty=false;return show(route,current,"Document saved.");
  }
  if(a==="create"||a==="map"){
    await api(a,args);close();return show("document",args.path);
  }
  if(a==="rule"){
    await api(a,args);return show("history","","Product check updated.");
  }
  if(a==="configure"){
    await api(a,args);return show("advice","","Settings saved. No connection was tested.");
  }
  if(a==="prepare"){
    const result=await api(a,args);
    preview={...args,authorize:result.authorize};
    modal("Review the exact request","<p>"+esc(result.destination.url||"Scripted locally")+" · "+esc(result.destination.model||"Fiction")+"</p><pre>"+esc(args.question)+"</pre>"+detail("Exact provider settings and request",pretty(result.destination)+pretty(result.request))+
      form("send",ack("I verified consent, destination, downstream services, costs and non-retention for this request. Sending cannot be undone."),"Send once")+btn("Cancel request","cancel"));
    return;
  }
  if(a==="send"){
    const turn=++generation;
    modal("Waiting for advice","<p>Data may have left this project. You can refuse the reply. Processing may continue.</p>"+btn("Cancel request","cancel"));
    try{
      const out=await api(a,{...args,...preview});
      if(turn===generation)modal("Untrusted suggestion",'<pre dir="auto">'+esc(out.untrusted_advice)+'</pre><p>The adviser has no decision authority.</p>'+(preview.selection?btn("Discard reply","src-dismiss"):btn("Reject advice","reject")+btn("Discard and revise","redirect")));
    }catch(e){if(turn===generation)throw e;}
    return;
  }
  if(a==="preview"){
    const result=await api(a,args);
    preview={...args,authorize:result.authorize};
    return modal("Review disclosure",disclosure(result)+
     form("release",ack("I verified this recipient, purpose, identity, rights, standing, consent, dependencies and withdrawals for these exact bytes."),"Authorize & download"));
  }
  if(a==="release"){
    const out=await api(a,{...args,...preview});
    download("history.json",out.bytes);
    return modal("Copy allocated","<p>Verify the download before delivery. Send this fingerprint through a separate trusted channel.</p><code>"+esc(preview.authorize)+"</code>");
  }
  if(a==="receive"){
    const {file,operation,...facts}=args;
    if(file.size>262144)throw Error("Choose a smaller snapshot.");
    const packet=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(await file.arrayBuffer());
    const result=await api(operation,{...facts,packet});
    f.reset();
    f.querySelector("button").textContent="Import history";
    return modal("Received history",'<p>Local authority unchanged. '+esc(result.status)+'</p>'+(result.display?pretty(result.display):""));
  }
  if(a!=="add"){args.id=current;args.at=lookup(current).revision;}
  const d=await api(a,args);
  close();await show("decision",d.id,"Recorded in the local journal.");
}
document.addEventListener("click",e=>{
  const button=e.target.closest("[data-act]");
  if(button)act(button.dataset.act,button.dataset.id).catch(err=>feedback(err.message,true));
});
document.addEventListener("submit",async e=>{
  e.preventDefault();
  const button=e.submitter;
  if(button)button.disabled=true;
  try{await submit(e.target);}catch(err){feedback(err.message,true);}
  finally{if(button)button.disabled=false;}
});
$("#menu").onclick=()=>$("#menu").setAttribute("aria-expanded",$("#nav").classList.toggle("shown"));
$("#refresh").innerHTML=icon("refresh")+"Refresh";
$("#refresh").onclick=()=>show().catch(e=>feedback(e.message,true));
async function dismiss(){
  if(preview?.question && content.querySelector('[data-act="cancel"]')){
    try{await cancel();}catch(err){feedback(err.message,true);}
  }else close();
}
$("#close").onclick=dismiss;
dialog.oncancel=e=>{e.preventDefault();dismiss();};
document.addEventListener("input",e=>{
  if(e.target.matches(".editor, .note")) dirty=true;
  const form=e.target.form;
  if(form?.elements.ack && e.target.name!=="ack")form.elements.ack.checked=false;
  if(e.target.name==="operation")form.querySelector("button").textContent=e.target.selectedOptions[0].textContent;
});
window.onbeforeunload=e=>{if(dirty){e.preventDefault();e.returnValue=true;}};
window.addEventListener("pageshow",e=>{if(e.persisted)location.reload();});
async function detect(){
  const previous=doc;
  if(!previous||dialog.open||document.hidden)return;
  try{
    const fresh=await api("open",{path:previous.path});
    if(doc===previous && fresh.hash!==previous.hash)$("#change").textContent="Changed externally. Copy your draft before using Refresh.";
  }catch(err){if(doc===previous)feedback(err.message,true);}
}
setInterval(detect,4000);
window.addEventListener("focus",detect);
show().catch(e=>{page.textContent="Unable to open project.";feedback(e.message,true);});
