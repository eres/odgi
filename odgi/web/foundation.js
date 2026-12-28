"use strict";
// Keep the notebook independent of provider settings, chat and browser storage.
const paths = {
  Foundation:["Start with an idea","Write a promise you can test."],
  Discovery:["Investigate existing designs","See what the evidence supports."],
  Inheritance:["Examine shared commitments","Decide which promises apply."],
  Evaluation:["Evaluate a change","Test a design against a promise."]
};
const prompts = {
  intent:["What’s your idea?","Write it as you would tell a colleague. Your first saved wording stays with the project."],
  people:["Who is this for?","Who might be left out, even if the design works as planned?"],
  protect:["What should they always be able to do?","Describe the outcome you want to protect."],
  edge:["When could this go wrong?","Imagine hitting your target while letting someone down."],
  cost:["What would you give up?","Consider a longer list, a slower task or fewer bookings."],
  first:["How might it work?","Describe one way to protect that outcome."],
  second:["What else could work?","Try a different route to the same outcome."],
  interpretation:["What connects those ideas?","Your interpretation can change. Keep it distinct from what you first wrote."],
  text:["What promise should survive either design?","Write a principle in your own words. Try “Even when …, people can still …”."],
  scope:["Where should it apply?","Name the people, situations and limits."],
  reason:["Why make this choice?","Explain the trade-off. Include a different direction you considered."],
  test:["How would you check a change?","Ask a question you can answer by looking at the experience."],
  guide:["How should the design express the principle?","Start with one solution. Write a concrete guideline that someone can check."]
};
let startRoute="", stage="", step="", parentId="";
const flow=(text,action,id="",cls="")=>btn(text,"flow-"+action,id,cls);
const pane=(body)=>'<article class="paper">'+body+'</article>';
const back=()=>flow("← Change route","routes","","link");
function routes(){
  return pane('<div class="index">'+heading("What would you like to do?")+
    Object.entries(paths).map(([name,[label,hint]],i)=>flow('<span class="kicker">0'+(i+1)+' / '+name+
      '</span><b>'+label+'</b><small>'+hint+'</small>',"choose",name,"entry")).join("")+
    '</div>'+(data.setup?flow("Advanced setup","advanced","","link"):link("Open full workspace","home"))+
    "");
}
function begin(){
  if(stage==="advanced")return back()+setup();
  if(!startRoute)return routes();
  const folder=data.root.split("/").pop();
  const name=folder.toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"").slice(0,60)||"project";
  return pane(back()+heading(paths[startRoute][0])+'<p>Keep your work in <strong>'+esc(folder)+'</strong>. Nothing is sent.</p>'+
    form("flow-plan",detail("Advanced · project ID and folder",field("Project ID","name",name)+"<pre>"+esc(data.root)+"</pre>"),"Preview project"));
}
function guided(){
  const [task,limit,action,cta]={
    Discovery:["Choose two screens and a failure state. Note the revision, what you see, a competing explanation and what is missing.",
      "A repeated pattern does not establish a commitment. Map your notes, then propose an interpretation.","addDoc","Map design notes"],
    Inheritance:["Find the source, revision and who can change it. Record whether it is a reference, voluntary adoption or binding mandate.",
      "Mapping a document grants no authority. Resolve uncertainty with the responsible person.","addDoc","Map a shared source"],
    Evaluation:["Choose an adopted promise and a design revision. Describe the change, then attach evidence to the proposal. Check the guideline and the broader outcome separately.",
      "A passing file check cannot establish consent or usability. Record gaps and dissent.","new","Propose a change"]
  }[startRoute];
  return pane(back()+heading(paths[startRoute][0])+warning()+'<p class="lead">'+task+'</p>'+
    (startRoute==="Evaluation"?summary():"")+'<p>'+limit+'</p><div class="actions">'+btn(cta,action,startRoute==="Evaluation" && latest() && eligible(latest())?lookup(latest().id).principle:"","primary")+
    link("Browse sources","sources")+link("Open documents","docs")+link("Review decisions","decisions")+'</div>'+guide());
}
function guide(){
  const name={Foundation:"design-principles",Inheritance:"authority-and-scope"}[startRoute]||"design-intelligence";
  return flow("Read the practice guide","read",name,"link");
}
function line(label,value){
  return value?'<div class="thought"><strong>'+esc(label)+'</strong><p>'+esc(value)+'</p></div>':"";
}
function exact(r){
  const d=lookup(r.id), n=r.notes;
  return d.choice===(r.kind==="principle"?n.text:n.guide) && d.reason===n.reason && d.current[d.principle]===r.hash;
}
function suggestId(){
  let i=data.decisions.length+1;
  while(lookup("change-"+i))i++;
  return "change-"+i;
}
function isFoundation(d){
  return d && data.foundation.records.find(r=>r.id===d.id);
}
function eligible(r){
  return lookup(r.id).source_current===true;
}
function reviewPage(d){
  const r=isFoundation(d);
  return pane(link("← Foundation","practice")+warning()+
    '<p class="kicker">'+r.kind+' · '+status(d)+'</p>'+heading(d.choice)+
    (eligible(r)?line("Scope",r.notes.scope)+line("Reason",d.reason)+line("Evaluation question",r.notes.test):
      '<p class="warning">Review the original source and any reopened parent before applying this decision.</p>')+
    (r.parent?line("Governing principle",r.notes.text):"")+
    d.holds.map(h=>line("Open objection",h)).join("")+
    '<div class="actions">'+(d.standing==="open" && eligible(r)?
      btn(data.paused?"Review pause":"Review & confirm","commit","","primary"):"")+
    (d.holds.length?btn("Record disposition","resolve"):d.renewal_required?btn("Record renewed review","renew"):"")+
    btn("Raise objection","challenge")+(d.standing==="open"&&!data.advice_paused?link("Optional second opinion","ask",d.id):"")+
    flow("Edit as a new draft","fork",r.id)+'</div>'+
    '<p class="dim">A draft leaves earlier decisions untouched. Only a person with authority may confirm.</p>'+
    detail("Advanced · evidence and decision history",files(d)+btn("Attach evidence","attach")+timeline(data.events.filter(e=>e.id===d.id))));
}
function foundationContext(d){
  const r=isFoundation(d);
  if(!r)return "";
  return '<section><p class="kicker">'+r.kind+' · '+status(d)+'</p>'+
    (exact(r)?line("Scope",r.notes.scope)+line("Evaluation question",r.notes.test):
    '<p class="warning">Changed outside Foundation. This decision no longer matches its original proposal. Check the file and decision history before acting.</p>')+
    link("Return to Foundation","practice")+'</section>';
}
function latest(){
  return data.foundation.records.filter(r=>r.kind==="principle" && lookup(r.id).standing==="decided")
    .sort((a,b)=>lastCommit(b)-lastCommit(a))[0];
}
function lastCommit(r){
  return data.events.map(e=>e.action==="commit"&&e.id===r.id).lastIndexOf(true);
}
function summary(){
  const r=latest();
  if(!r)return "<p>No confirmed Foundation principle yet.</p>";
  const d=lookup(r.id);
  return '<p class="kicker">Last confirmed principle · version '+data.events.slice(0,lastCommit(r)+1).filter(e=>e.action==="commit" && isFoundation(lookup(e.id))?.kind==="principle").length+'</p>'+
    '<p class="promise">'+esc(d.choice)+'</p>'+line("Reason",d.reason)+(exact(r)?line("Scope",r.notes.scope)+line("Evaluation question",r.notes.test):
    '<p class="warning">Source changed. Verify the approved revision in history before applying it.</p>')+
    (data.paused?"<p>Application paused. Review the outstanding concerns.</p>":"");
}
function desk(){
  const b=data.foundation,r=latest(), pending=b.records.filter(x=>lookup(x.id).standing==="open");
  const same=r && ["text","scope","reason","test"].every(k=>r.notes[k]===b.notes[k]);
  const canGuide=same && exact(r) && !data.paused;
  const objections=data.decisions.flatMap(d=>d.holds);
  const next=data.paused?"Review the pause":pending.length?"Review your proposal":r?"Test a change":"Continue your note";
  return pane(back()+(r?'<h1 class="kicker">Foundation</h1>':heading("Foundation"))+warning()+summary()+
    (r&&!pending.length&&!data.paused?'':'<h2>Next · '+next+'</h2>')+'<div class="actions">'+
    (pending.length?btn("Review proposal","decision",pending.at(-1).id,"primary"):
      r?flow("Evaluate a change","choose","Evaluation","primary"):"")+
    (canGuide?flow("Draft a guideline","guideline",r.id):"")+
    (b.step!=="review"?flow("Resume note","step",b.step):"")+flow("Review notes","step","review")+
    '</div>'+
    b.records.filter(x=>x!==r).reverse().map(x=>{
      const d=lookup(x.id);
      return '<div class="event"><span class="state">'+x.kind+' · '+status(d)+(eligible(x)?"":" · check source or parent")+'</span>'+
        line("Decision",d.choice)+link("Inspect or object","decision",d.id)+
        (d.standing==="open"&&!data.advice_paused?link("Optional second opinion","ask",d.id):"")+'</div>';
    }).join("")+
    '<h2>Evidence & dissent</h2>'+(r?link("Inspect or object","decision",r.id):"")+line("Product check",({unconfigured:"No check set up yet.",indeterminate:"Observation unavailable.",pass:"Check passed.",fail:"Check failed."})[data.product.finding])+
    data.decisions.map(d=>Object.keys(d.evidence).map(k=>line(d.choice,d.evidence[k]===d.current[k]?"Attachment matches":"Changed or missing")).join("")).join("")+
    (objections.length?objections.map(o=>line("Objection",o)).join(""):"<p>No open objections.</p>")+
    link("Inspect evidence and history","history")+detail("Original intent and earlier drafts",line("Original",b.original)+
      b.log.map(l=>line(l.outcome,l.notes.text)+line("Reason",l.why)+detail("Saved notes",pretty(l.notes))).join(""))+
    link("Sources","sources")+flow("Save a readable copy","copy")+link("Full workspace","home")+guide());
}
function note(){
  const b=data.foundation, n=b.notes;
  const keys=Object.keys(prompts).filter(k=>k!=="guide");
  if(step==="review"){
    return pane(back()+heading("Review your idea")+line("Original intent",b.original)+
      keys.map(k=>flow('<strong>'+prompts[k][0]+'</strong><span>'+esc(n[k]||"Add a note")+'</span>',"step",k,"entry")).join("")+
      '<p>Only the promise, scope, reason and evaluation question are needed for a proposal.</p>'+
      '<div class="actions">'+flow("Preview principle","preview","principle","primary")+flow("Defer","outcome","Deferred")+
      flow("Reject draft","outcome","Rejected")+flow("Finish for now","desk")+'</div>'+guide());
  }
  const [question,hint]=prompts[step], i=keys.indexOf(step),isGuide=step==="guide";
  const value=(isGuide && b.parent!==parentId?undefined:n[step])??(isGuide?n.first||n.second||"":step==="text"?n.protect||"":"");
  return pane(back()+'<p class="kicker">'+(isGuide?"Proposed guideline":"Foundation · "+(i+1)+" / "+keys.length)+'</p>'+
    heading(question)+'<p class="lead">'+hint+'</p>'+(isGuide?line("Principle",n.text):"")+
    '<form data-form="flow-note"><label>Your note<textarea class="note" name="value" maxlength="'+
    (["text","guide","reason"].includes(step)?512:3000)+'">'+esc(value)+'</textarea></label>'+
    '<p class="dim">Saved privately when you continue. You can edit this later.</p><div class="actions">'+
    primary(isGuide?"Save & preview guideline":"Save & continue")+
    (i>0?flow("Back","step",keys[i-1]):"")+(!isGuide?flow("Skip","step",keys[i+1]||"review"):"")+
    flow("Save for later","later")+'</div></form>'+
    sourceContext()+detail("Read your notes",line("Original intent",b.original)+keys.map(k=>line(prompts[k][0],n[k])).join(""))+
    flow("Review all notes","step","review")+guide());
}
function practice(){
  if(stage==="routes")return routes();
  if(startRoute && startRoute!=="Foundation")return guided();
  if(stage==="note")return note();
  return data.foundation.records.length || Object.keys(data.foundation.notes).length?desk():routes();
}
function portable(){
  const b=data.foundation;
  const block=(label,value)=>value?"\n## "+label+"\n\n    "+value.replaceAll("\n","\n    ")+"\n":"";
  return "# Private project snapshot · "+data.name+"\n\n"+new Date().toISOString()+
    "\n\n"+(data.paused?"Paused. Review outstanding objections or renewals.":"Check current authority before use.")+
    block("Original intent",b.original)+
    Object.entries(prompts).map(([k,[label]])=>block("Working note · "+label,b.notes[k])).join("")+
    b.log.map(l=>block(l.outcome,JSON.stringify(l.notes))+block("Why",l.why)).join("")+
    b.records.map(r=>{
      const d=lookup(r.id);
      return "\n# "+r.id+" · "+status(d)+(latest()?.id===r.id?" · last confirmed principle":"")+
        (r.parent?" · for "+r.parent:"")+"\n"+block("Decision text",d.choice)+block("Reason",d.reason)+
        (eligible(r)?"":"\nSource or parent changed. Verify against the journal.\n")+
        block("Original scope",r.notes.scope)+block("Original evaluation question",r.notes.test)+
        block("Open objections",d.holds.join("\n"))+block("Evidence",JSON.stringify(d.evidence))+
        block("Current files",JSON.stringify(d.current));
    }).join("")+block("Product check",JSON.stringify(data.product))+
    block("Next",data.paused?"Review the hold.":data.foundation.records.some(r=>lookup(r.id).standing==="open")?
      "Review open proposals.":latest()?"Evaluate the next change.":"Continue your draft.");
}
async function outline(kind){
  const args={kind,parent:parentId,stamp:data.foundation.stamp};
  const out=await api("outline",args);
  preview={...args,proof:out.proof,upgrade:true};
  const n=data.foundation.notes;
  modal("Review proposed "+kind,line("Text",kind==="principle"?n.text:n.guide)+line("Scope",n.scope)+
    line("Reason",n.reason)+line("Evaluation question",n.test)+
    '<p>Creates a new file in the governance folder with your notes and an open decision. Approval is separate.</p>'+
    detail("Advanced · exact path and Markdown","<pre>"+esc(data.root+"/"+out.path+"\n"+out.body)+"</pre>")+
    form("flow-propose",ack(data.foundation.records.length?"These notes are safe to save in this project.":"These notes are safe to save. I agree to upgrade this project for Foundation. Older ODGI versions will no longer open it."),"Create proposal"));
}
async function saveNote(value,later){
  const keys=Object.keys(prompts), next=keys[keys.indexOf(step)+1];
  const target=later?step:(!next||next==="guide"?"review":next);
  data.foundation=await api("note",{stamp:data.foundation.stamp,field:step,value,step:target,parent:parentId});
  dirty=false;
  if(later)return flowAction("desk");
  if(step==="guide")return outline("guideline");
  return flowAction("step",target);
}
async function flowAction(action,id){
  if(action==="prompt"){
    const q=$('[name="question"]');q.value=id+q.value;q.focus();return;
  }
  if(action==="read"){
    const out=await api("guide",{name:id});
    return modal("Practice guide",'<div class="reading">'+out.text.split("\n").map(l=>
      l.startsWith("#")?"<h3>"+esc(l.replace(/^#+ /,""))+"</h3>":"<p>"+esc(l.replace(/\[([^\]]+)\]\([^)]+\)/g,"$1").replaceAll("**",""))+"</p>").join("")+"</div>");
  }
  if(action==="copy"){
    const state=await api("state");
    if(state.foundation.stamp!==data.foundation.stamp)throw Error("Project changed. Refresh first.");
    data=state;
    return modal("Private reading copy","<p>Includes drafts, objections and the full journal. The separate source inventory is excluded. Keep the download private. This dated snapshot cannot transfer authority.</p>"+
      form("flow-download",ack("Save this private copy in my browser downloads."),"Download copy"));
  }
  if(action==="fork"){
    const r=isFoundation(lookup(id));
    return modal("Edit this version?",line("Starting text",r.kind==="principle"?r.notes.text:r.notes.guide)+
      form("flow-fork",'<input type="hidden" name="id" value="'+esc(id)+'">'+
      ack("Keep the working notes in history and open this saved proposal as a new draft."),"Open draft"));
  }
  if(action==="preview")return outline(id);
  if(action==="later")return saveNote($(".note").value,true);
  if(action==="outcome")return modal(id+" draft",form("flow-outcome",'<input type="hidden" name="outcome" value="'+id+'">'+
    area("Why?","why")+"<p>Records this draft only. Existing decisions are unchanged.</p>","Record decision"));
  if(dirty&&!confirm("Leave without saving your latest edit?"))return;
  dirty=false;
  stage=action;
  if(action==="routes"||action==="advanced")startRoute="";
  if(action==="choose"){
    startRoute=id;
    if(id==="Discovery" && !data.setup)return show("sources","");
    if(id==="Foundation" && (!data.foundation || !Object.keys(data.foundation.notes).length)){
      step="intent";stage="note";
    }
  }
  if(action==="step"){
    if(id==="guide")parentId=data.foundation.parent||"";
    step=id;stage="note";startRoute="Foundation";
  }
  if(action==="guideline")parentId=id,step="guide",stage="note",startRoute="Foundation";
  return show("practice","");
}
async function flowSubmit(action,args){
  if(action==="plan"){
    const plan={name:args.name,paths:"",templates:false,purpose:""};
    const result=await api("plan",plan);
    preview={...plan,proof:result.proof};
    return modal("Review project","<p>Create a project marker in <strong>"+esc(data.root.split("/").pop())+
      "</strong> and a private record for notes and decisions under your account. Existing files stay untouched.</p>"+
      detail("Advanced · exact locations",pretty(result.report))+form("apply",ack("Create this local project."),"Create project"));
  }
  if(action==="fork"){
    const r=isFoundation(lookup(args.id));
    const target=r.kind==="principle"?"review":"guide";
    data.foundation=await api("fork",{...args,step:target,stamp:data.foundation.stamp});
    close();return flowAction("step",target);
  }
  if(action==="note")return saveNote(args.value,false);
  if(action==="download"){
    const journal=await api("journal"), fresh=await api("state");
    if(fresh.foundation.stamp!==data.foundation.stamp)throw Error("Changed. Close and refresh first.");
    data=fresh;
    download("private-practice.md",portable()+"\n"+journal);close();return;
  }
  if(action==="outcome"){
    await api("outcome",{...args,step:"review",stamp:data.foundation.stamp});
    close();return flowAction("desk");
  }
  if(action==="propose"){
    const d=await api("propose",{...preview,...args});
    close();stage="desk";return show("decision",d.id,"Proposal saved. Review before adopting.");
  }
}
