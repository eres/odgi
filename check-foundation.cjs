/* Offline DOM simulation against the installed Python dispatcher. Requires jsdom. */
const {JSDOM}=require("jsdom");
const {execFileSync:run}=require("node:child_process");
const fs=require("node:fs"),path=require("node:path"),os=require("node:os");
const assert=require("node:assert/strict");
const home=fs.mkdtempSync(path.join(os.tmpdir(),"foundation-"));
const app=path.join(home,"odgi"),cwd=path.join(home,"tools");
const env={PATH:process.env.PATH,HOME:home};
const dispatch=run("python3",["-B","-c","from test_foundation import DISPATCH; print(DISPATCH)"],{encoding:"utf8"});
let w;
const asset=name=>run("unzip",["-p",app,"odgi/web/"+name],{encoding:"utf8"});
const tick=()=>new Promise(resolve=>setImmediate(resolve));
const $=selector=>w.document.querySelector(selector);
function shot(name){
  if(!process.env.CAPTURE_DIR)return;
  const copy=w.document.documentElement.cloneNode(true);
  copy.querySelectorAll("script,link").forEach(el=>el.remove());
  copy.querySelectorAll("textarea").forEach(el=>el.textContent=el.value);
  const style=w.document.createElement("style");
  style.textContent=asset("style.css");
  copy.querySelector("head").append(style);
  const html="<!doctype html>"+copy.outerHTML;
  assert(!html.includes(home) && !html.includes("/Users/"));
  fs.writeFileSync(path.join(process.env.CAPTURE_DIR,name+".html"),html);
}
async function open(){
  if(w)w.close();
  w=new JSDOM(asset("index.html"),{url:"http://127.0.0.1/",runScripts:"outside-only"}).window;
  w.scrollTo=w.HTMLElement.prototype.scrollIntoView=()=>{};
  w.HTMLDialogElement.prototype.showModal=function(){this.open=true;};
  w.HTMLDialogElement.prototype.close=function(){this.open=false;};
  w.fetch=async(url,{body})=>{
    assert.equal(url,"/api");
    const result=JSON.parse(run("python3",["-IB","-c",dispatch,app],{env,cwd,input:body,encoding:"utf8"}));
    return {ok:!result.refusal,json:async()=>result.refusal?{error:result.refusal}:result};
  };
  w.eval(asset("sources.js")+"\n"+asset("foundation.js")+"\n"+asset("app.js"));
  await tick();
}
async function click(label){
  const root=$("dialog[open]")||$("#page");
  const b=[...root.querySelectorAll("button")].find(b=>b.textContent===label || b.querySelector("b")?.textContent===label);
  assert(b,label+" missing on "+root.textContent.slice(0,200));
  b.click();await tick();
  assert(!$(".fail")?.textContent&&!$("#error").textContent,$("#error").textContent+$("#feedback").textContent);
}
async function confirm(label){
  $("dialog [name=ack]").click();await click(label);
}
async function test(){
  fs.mkdirSync(cwd);
  run("python3",["-B","install.py",app]);
  await open();shot("routes");
  await click("Start with an idea");await click("Preview project");
  assert.deepEqual(fs.readdirSync(cwd),[]);
  await confirm("Create project");
  for(const text of ["Share tools across the neighborhood.","Residents planning repairs","Find tools even on loan","The last ladder is on loan","A longer list","Label borrowed tools","Keep a directory","Availability can change without removing a tool.","Keep active tools discoverable even on loan.","All active tools","People plan repairs in advance.","Can someone still find the borrowed ladder?"]){
    $(".note").value=text;
    if(text==="Residents planning repairs"){
      await click("Save for later");await open();await click("Resume note");
      assert.equal($(".note").value,text);shot("note");
    }
    await click("Save & continue");
  }
  await click("Preview principle");await confirm("Create proposal");
  await click("Review & confirm");await confirm("Confirm decision");
  await open();shot("return");
  assert($("#page").textContent.includes("Can someone still find the borrowed ladder?"));
  await click("Draft a guideline");assert.equal($(".note").value,"Label borrowed tools");
  await click("Save for later");await open();await click("Resume note");
  await click("Save & preview guideline");await confirm("Create proposal");
  await click("Review & confirm");await confirm("Confirm decision");
  await open();
  for(const label of ["Investigate existing designs","Examine shared commitments","Evaluate a change"]){
    await click("← Change route");await click(label);await click("Read the practice guide");
    assert($("dialog").textContent.includes("Discussion draft"));$("#close").click();
  }
  console.log("PASS fictional DOM walkthrough with installed dispatcher, restart and four routes");
}
test().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>{w?.close();fs.rmSync(home,{recursive:true,force:true});});
