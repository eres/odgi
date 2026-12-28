/* Optional developer walkthrough with installed Playwright and Chromium. Fictional only. */
const {chromium}=require(process.env.ODGI_CHROME?"playwright-core":"playwright");
const assert=require("node:assert/strict");
const fs=require("node:fs"), os=require("node:os"), path=require("node:path");
const {spawn,execFileSync}=require("node:child_process");
const {createInterface}=require("node:readline");
const {createHash}=require("node:crypto");
const home=fs.mkdtempSync(path.join(os.tmpdir(),"odgi-test-"));
const app=path.join(home,"app");
const env={PATH:process.env.PATH,HOME:home};
const capture=process.env.CAPTURE_DIR;
const servers=new Set();
const cli=(cwd,...args)=>execFileSync(app,["--json",...args],{cwd,env,encoding:"utf8",stdio:"pipe"});
async function session(cwd){
  const proc=spawn(app,["ui","--no-open"],{cwd,env});
  servers.add(proc);
  for await(const line of createInterface({input:proc.stdout})){
    if(line.startsWith("http://127.0.0.1:"))return {proc,url:line};
  }
  throw Error("Could not open session");
}
async function foundation(browser){
  const project=path.join(home,"tool-library");
  fs.mkdirSync(project);
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("request",req=>{if(!req.url().startsWith("http://127.0.0.1:"))errors.push("unexpected origin");});
  page.setDefaultTimeout(6000);
  const click=name=>page.getByRole("button",{name,exact:true}).click();
  const confirm=async name=>{
    await page.locator("dialog [name=ack]").check();
    await click(name);
    await page.locator("dialog").waitFor({state:"hidden"});
  };
  async function shots(label){
    for(const width of [390,1280]){
      await page.setViewportSize({width,height:900});
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      if(capture)await page.screenshot({path:path.join(capture,"foundation-"+label+"-"+width+".png"),fullPage:true});
    }
  }
  let server=await session(project);
  await page.goto(server.url);
  await page.getByRole("heading",{name:"What would you like to do?"}).waitFor();
  async function proof(label){
    const frame=await page.screenshot({type:"jpeg",quality:75,fullPage:true});
    for(const part of frame.toString("base64").match(/.{1,4000}/g))console.log("VIEW-"+label+" "+part);
  }
  await proof("before");
  const baseline=await page.locator('link').getAttribute('href');
  const css=await (await page.request.get(new URL(baseline,server.url).href)).text();
  const common=`
    :root{--paper:#fcfbf9;--ink:#262522;--accent:#31302e;--dim:#63625e;--line:#deddd8;--pale:#eeede9}
    .quiet header {padding:26px 5%}.quiet .brand{font:600 17px system-ui;letter-spacing:.08em}
    .brand svg{width:24px}.quiet .bar,.paper details{display:none}
    .paper .kicker {font:500 12px system-ui;letter-spacing:.08em;color:var(--dim)}
    .paper .entry b {font:500 21px system-ui;letter-spacing:-.035em}
    .paper .entry small {font:400 15px/1.5 system-ui}
    .paper .entry:after{content:"→";position:absolute;right:12px;top:40%;font-size:22px}
    .paper .entry{position:relative;padding:20px 40px 20px 4px}
    .paper .link{font-size:14px;margin-top:14px}
  `;
  let variation="";
  await page.route("**/style.css",r=>r.fulfill({contentType:"text/css",body:css+common+variation}));
  for(const [key,rules] of Object.entries({
    index:`.quiet main{max-width:1120px;padding-top:11vh}.paper{display:grid;grid-template-columns:41% 59%;align-items:start}.paper .heading{grid-row:1/5;margin:14px 45px 0 0}.paper h1{font:normal 62px/1.04 Georgia;letter-spacing:-.055em}.paper .entry{grid-column:2;display:grid;grid-template-columns:150px 1fr;align-items:center;padding-block:26px}.entry small{grid-column:2}.paper .link{grid-column:2;justify-self:start}`,
    essay:`.quiet main{max-width:830px;padding-top:5vh}.paper h1{font-size:52px}.paper .entry{padding-block:18px}.paper .entry b{font:normal 26px Georgia}.paper .entry .kicker{float:right;margin:14px 20px}`,
    chooser:`.quiet main{max-width:1050px;padding-top:7vh}.paper{display:grid;grid-template-columns:1fr 1fr;gap:14px}.paper .heading{grid-column:1/-1;justify-content:center;margin-bottom:40px}.paper h1{font:500 42px system-ui;letter-spacing:-.05em}.paper .entry{border:1px solid #d0cfc9;border-radius:14px;padding:28px;min-height:184px}.paper .entry b{margin:24px 0 8px}.paper .entry:after{top:20px;right:28px}.paper .link{grid-column:1/-1;justify-self:center}`
  })){
    variation=rules;
    await page.reload();await page.locator(".paper").waitFor();await proof(key);
  }
  await page.unroute("**/style.css");await page.reload();await page.locator(".paper").waitFor();
  await shots("routes");
  const start=page.getByRole("button",{name:/Start with an idea/});
  await start.focus();await page.keyboard.press("Enter");
  await click("Preview project");await confirm("Create project");
  const note=page.locator(".note");
  for(const text of ["Share tools.","Residents planning repairs","Find borrowed tools","The last ladder is on loan",
    "A longer list","Label borrowed tools","Keep a directory","Loans affect timing, not discovery.",
    "Keep active tools discoverable even on loan.","All active tools","People plan repairs in advance.",
    "Can someone find a borrowed ladder?"]){
    await note.fill(text);
    if(text==="Residents planning repairs"){
      await click("Save for later");
      await page.getByText("Resume note",{exact:true}).waitFor();
      server.proc.kill();server=await session(project);await page.goto(server.url);
      await click("Resume note");assert.equal(await note.inputValue(),text);
      await shots("note");
    }
    const previous=await page.locator("h1").innerText();
    await click("Save & continue");
    await page.waitForFunction(old=>document.querySelector("h1")?.innerText!==old,previous);
  }
  await click("Preview principle");await confirm("Create proposal");
  await click("Review & confirm");await confirm("Confirm decision");
  await page.getByText("principle · Confirmed",{exact:true}).waitFor();
  await page.reload();await page.getByText("Draft a guideline",{exact:true}).waitFor();
  await shots("return");
  await click("Save a readable copy");
  const saved=page.waitForEvent("download");
  await confirm("Download copy");
  const snapshot=fs.readFileSync(await (await saved).path(),"utf8");
  assert(snapshot.includes("Keep active tools discoverable even on loan.") && snapshot.includes("People plan repairs in advance."));
  assert(snapshot.includes("Can someone find a borrowed ladder?") && snapshot.includes("Share tools."));
  await click("Draft a guideline");assert.equal(await note.inputValue(),"Label borrowed tools");
  await click("Save & preview guideline");await confirm("Create proposal");
  await click("Review & confirm");await confirm("Confirm decision");
  await page.getByText("guideline · Confirmed",{exact:true}).waitFor();
  assert.deepEqual(errors,[]);
  await page.close();server.proc.kill();
  console.log("PASS Foundation, keyboard entry, separate adoption, restart, 390 and 1280");
}
async function walk(browser){
  const p=await browser.newPage({viewport:{width:1280,height:900},reducedMotion:"reduce"});
  const errors=[];
  p.on("pageerror",e=>errors.push(e.message));
  p.on("request",req=>{if(!req.url().startsWith("http://127.0.0.1:"))errors.push("unexpected origin");});
  p.setDefaultTimeout(5000);
  const by=(s)=>p.locator(s);
  const click=name=>p.getByRole("button",{name,exact:true}).click();
  const type=(name,v)=>by('[name="'+name+'"]').last().fill(v);
  const seen=s=>p.getByText(s,{exact:true}).first().waitFor();
  const ack=()=>by('[name="ack"]').last().check();
  const nav=async id=>{
    if(await by("#menu").isVisible())await click("Menu");
    await by('nav [data-act="'+id+'"]').click();
    await by('nav [data-act="'+id+'"][aria-current]').waitFor({state:"attached"});
  };
  const shots=async label=>{
    for(const width of [390,768,1440,1280]){
      await p.setViewportSize({width,height:900});
      await p.evaluate(()=>window.scrollTo(0,0));
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
          [...document.querySelectorAll("dialog[open]")].every(d=>d.scrollWidth<=d.clientWidth)),label+" "+width);
      if(capture)await p.screenshot({path:path.join(capture,label+"-"+width+".png")});
    }
  };
  const dir=path.join(home,"fresh"), other=path.join(home,"map");
  fs.mkdirSync(dir);fs.mkdirSync(other);
  try{
    let s=await session(dir);
    await p.goto(s.url);
    await seen("What would you like to do?");
    await p.keyboard.press("Tab");
    assert.equal(await by(":focus").innerText(),"Skip to workspace");
    await p.keyboard.press("Enter");await p.reload();await seen("What would you like to do?");
    await click("Advanced setup");
    await type("name","letterpress");
    await type("purpose","Give letterers a private space to compare drafts before sharing their work with the print workshop.");
    await click("Preview setup");await seen("Review setup");
    assert.deepEqual(fs.readdirSync(dir),[]);
    await ack();await click("Apply setup");await seen("Workspace ready.");
    await click("New proposal");
    await by("dialog").waitFor();await p.keyboard.press("Escape");await by("dialog").waitFor({state:"hidden"});
    assert.equal(await by(":focus").innerText(),"New proposal");
    await p.keyboard.press("Enter");
    await type("choice","Keep the first sketch private");
    await type("reason","Letterers need room to experiment before inviting a critique. A shared canvas could make unfinished work public.");
    await by('dialog summary').click();await type("id","sketch");
    await click("Save proposal");await seen("Recorded in the local journal.");
    assert.equal(JSON.parse(cli(dir,"decision","show","sketch")).standing,"open");
    const principle="governance/Principles.md";
    cli(dir,"decision","add","compare",principle,"Compare two proofs side by side","Check spacing without switching tabs.");
    cli(dir,"decision","add","captions",principle,"Add text descriptions to proofs","Make the differences available without relying on color.");
    const note=path.join(dir,"notes.md");
    fs.writeFileSync(note,"Independent fictional observation");
    cli(dir,"check","--set","notes.md","Independent fictional observation");
    await click("Refresh");await seen("Check passed");
    await click("Attach evidence");await type("file","notes.md");await click("Attach file");
    await seen("Matches attachment");
    await click("Inspect file");await seen("Independent fictional observation");await click("Close");
    fs.writeFileSync(note,"Changed");
    await click("Refresh");await seen("Changed · attach again");await seen("Check failed");
    fs.writeFileSync(note,"Independent fictional observation");
    await nav("home");await seen("Compare two proofs side by side");await shots("overview");
    await p.setViewportSize({width:390,height:850});
    await nav("decisions");
    await by('[data-id="sketch"].entry').click();
    await seen("Human review");
    await click("Raise objection");await type("objection","Fictional Jo asks who can access an unfinished sketch.");
    await by("dialog").getByRole("button",{name:"Raise objection"}).click();
    await seen("Record disposition");
    s.proc.kill();s=await session(dir);await p.goto(s.url);
    await seen("Confirmation and export paused across this project");
    await by('[data-id="sketch"].entry').click();await seen("Record disposition");
    await shots("objection");
    const rev=JSON.parse(cli(dir,"decision","show","sketch")).revision;
    assert.throws(()=>cli(dir,"decision","commit","sketch","--at",rev,"--confirm"),e=>e.status===3);
    await click("Review pause");await seen("Confirmation paused");
    await click("Close");await click("Record disposition");await type("disposition","Fictional independent review by Lee verified permissions and consent.");
    await ack();await click("Record review");await by("dialog").waitFor({state:"hidden"});
    await click("Ask for a second opinion");await seen("Second opinion");
    await by('[name="provider"]').selectOption("fiction");await click("Replace settings");await seen("Question");
    await type("question","Would login help?");await click("Preview request");await seen("Review the exact request");
    await click("Cancel request");await by("dialog").waitFor({state:"hidden"});
    assert.equal(JSON.parse(cli(dir,"adviser","list")).turn,null);
    await type("question","Could a new member sketch?");await click("Preview request");await ack();await click("Send once");
    await seen("Untrusted suggestion");await click("Reject advice");await seen("Advice discarded. Nothing changed.");
    assert.equal(JSON.parse(cli(dir,"decision","show","sketch")).standing,"open");
    await click("Review & confirm");await ack();await click("Confirm decision");await seen("sketch · Confirmed");
    await nav("exchange");await type("audience","studio");await by('[data-form="preview"] [name="purpose"]').fill("Compare interaction patterns");
    await click("Preview disclosure");await seen("Review disclosure");await shots("disclosure");
    await ack();
    const download=p.waitForEvent("download");await click("Authorize & download");
    const packet=path.join(home,"packet.json");await (await download).saveAs(packet);
    const hash=createHash("sha256").update(fs.readFileSync(packet)).digest("hex");
    assert(!fs.readFileSync(packet,"utf8").includes("Fictional Jo"));
    await click("Close");
    await nav("docs");await by('[data-id="'+principle+'"]').click();
    await by(".editor").fill("Local draft");
    fs.writeFileSync(path.join(dir,principle),"Edited externally");
    await ack();await click("Save document");await seen("Changed outside this editor. Copy your draft before reloading.");
    assert.equal(await by(".editor").inputValue(),"Local draft");
    p.on("dialog",d=>d.accept());
    await click("Refresh");await p.waitForFunction(()=>document.querySelector(".editor").value==="Edited externally");
    fs.writeFileSync(path.join(other,"Practice.md"),"\n# Studio pledge\r\nKeep an original draft.\r\n");
    execFileSync("git",["init","-q"],{cwd:other,env});
    const original=fs.readFileSync(path.join(other,"Practice.md"));
    s=await session(other);await p.goto(s.url);await seen("What would you like to do?");await click("Advanced setup");
    await type("name","studio");await by('[name="templates"]').uncheck();await type("paths","Practice.md");
    await click("Preview setup");await ack();await click("Apply setup");await seen("Workspace ready.");
    assert.deepEqual(original,fs.readFileSync(path.join(other,"Practice.md")));
    await nav("exchange");
    for(const [op,expected] of [["import","historical"],["withdraw","withdrawn"],["read","Withheld."]]){
      await by('[name="operation"]').selectOption(op);
      await by('[name="file"]').setInputFiles(packet);
      await type("source","letterpress");await type("purpose","Compare interaction patterns");await type("hash",hash);
      assert(!await by('[name="ack"]').isChecked());
      await ack();await by('[data-form="receive"] button').click();
      if(op==="read")await seen(expected);
      else{await seen("Local authority unchanged. "+expected);await click("Close");}
    }
    assert.deepEqual(JSON.parse(cli(other,"status")).decisions,{});
    assert.deepEqual(errors,[]);
    console.log("PASS",browser.version(),"fresh + existing Git, keyboard, shared state, interruption, advice, withdrawal, four widths");
  }catch(err){
    console.error((await by("body").innerText()).replaceAll(home,"<temporary>").slice(-800));throw err;
  }finally{await p.close();}
}
(async()=>{
  let browser;
  try{
    execFileSync("python3",["-B",path.join(__dirname,"install.py"),app]);
    browser=await chromium.launch({headless:true,executablePath:process.env.ODGI_CHROME});
    await foundation(browser);
    await walk(browser);
  }finally{
    if(browser)await browser.close();
    for(const server of servers)server.kill();
    fs.rmSync(home,{force:true,recursive:true});
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
