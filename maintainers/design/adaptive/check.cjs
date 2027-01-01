// Run against a local trial using disposable browser profiles and synthetic text.
const {chromium,webkit}=require("playwright");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const base=process.env.TRIAL_URL || "http://127.0.0.1:3879/";
assert.match(base,/^http:\/\/127\.0\.0\.1:\d+\/$/);
const out=process.env.CAPTURES;
const errors=[];
async function run(browser,mode,width,height,dark=false,zoom=false) {
  let zoomContext, tmp;
  if(zoom) {
    tmp=fs.mkdtempSync(path.join(require("node:os").tmpdir(),"adaptive-zoom-"));
    const ext=path.join(tmp,"zoom");
    fs.mkdirSync(ext);
    fs.writeFileSync(path.join(ext,"manifest.json"), JSON.stringify({
      manifest_version:3,name:"Trial zoom",version:"1.0",background:{service_worker:"worker.js"}
    }));
    fs.writeFileSync(path.join(ext,"worker.js"),"chrome.runtime.onInstalled.addListener(()=>{});");
    zoomContext=await chromium.launchPersistentContext(path.join(tmp,"profile"),{
      channel:"chromium",viewport:{width:width*2,height:height*2},reducedMotion:"reduce",
      args:["--disable-extensions-except="+ext,"--load-extension="+ext]
    });
  }
  const page=zoom?zoomContext.pages()[0]:await browser.newPage({viewport:{width,height},reducedMotion:"reduce"});
  page.setDefaultTimeout(4500);
  page.on("pageerror",e=>errors.push(String(e)));
  const $=sel=>page.locator(sel);
  const button=a=>$('[data-act="'+a+'"]:visible').first();
  const click=a=>button(a).click();
  const shot=async name=>{
    if(out) await page.screenshot({path:path.join(out,mode+"-"+width+"-"+name+".png")});
    const overflow=await page.evaluate(()=>[...document.querySelectorAll("body,aside,#conversation,.canvas,.frame,.toolbar,.head,.flow,dialog[open],.paper")]
      .filter(e=>e.clientWidth&&e.scrollWidth>e.clientWidth+2).map(e=>[e.className,e.clientWidth,e.scrollWidth]));
    assert.deepEqual(overflow,[],name+" overflow "+JSON.stringify(overflow));
  };
  const idea=$("#idea");
  const mobile=width<=840;
  await page.goto(base+"?mode="+mode);
  await idea.waitFor();
  assert.equal(await idea.getAttribute("placeholder"),"Escribe una idea o pregunta.");
  if(zoom) {
    const worker=zoomContext.serviceWorkers()[0] || await zoomContext.waitForEvent("serviceworker",{timeout:5000});
    await worker.evaluate(async()=>{
      const [tab]=await chrome.tabs.query({active:true});
      await chrome.tabs.setZoom(tab.id,2);
    });
    await page.waitForFunction(()=>innerWidth===720 && devicePixelRatio===2);
  }
  if(dark) {
    if(mobile) await click("menu");
    await click("settings");await click("theme");await click("close");
  }
  await shot("start");
  await click("survey");
  await $("#measure").check();
  await $('[data-field="7"]').fill("Comentario de prueba");
  await click("close");
  const original="Una idea sin terminar…\n"+"línea de trabajo\n".repeat(20);
  await idea.fill(original);
  await idea.evaluate(el=>{el.setSelectionRange(4,13,"backward");el.scrollTop=48;});
  const position=()=>idea.evaluate(e=>[e.value,e.selectionStart,e.selectionEnd,e.selectionDirection,e.scrollTop]);
  const before=await position();
  if(mobile) await click("mobileActivity");
  await click("open:0");
  assert.equal(await idea.isVisible(),mode!=="B"&&!mobile);
  if(!mobile)assert.equal(await $("nav").isVisible(),mode==="C"||mode==="A"&&width>=1250);
  await shot("open");
  await $('[data-sample="0"]').fill("Muestra acotada");
  await click("sample:0:save");
  await click("both");
  assert.equal(await $(".frame").count(),2);
  await shot("compare");
  await click("solo:1");
  await click("sample:1:resume");
  await click("both");
  await click("mark");
  await button("pin:1:thread").press("Enter");
  await $('textarea[name="text"]').fill("Observación de prueba");
  await $('[name=principle]').selectOption("P05");
  await shot("annotate");
  await $("#annotation button").click();
  await click("discuss:"+await page.evaluate(()=>JSON.parse(localStorage["odgi-eval-v1/0/"+new URL(location).searchParams.get("mode")]).notes[0].id));
  await idea.fill("Discusión privada");
  await click("send");
  await idea.fill("Respuesta incompleta");
  if(mobile) await click("mobileActivity");
  await click("simulate");
  if(mobile) await click("mobileTalk");
  await idea.focus();
  await page.waitForTimeout(3180);
  assert(await idea.evaluate(e=>e===document.activeElement));
  assert.equal(await idea.inputValue(),"Respuesta incompleta");
  if(mobile) await click("mobileActivity");
  await click("solo:0");
  assert.equal(await $(".marked").count(),0);
  assert.equal(await $('[data-sample="0"]').inputValue(),"Muestra acotada");
  await click("solo:1");
  assert.equal(await $(".marked.thread").count(),1);
  await $(".noteRow").click();
  await $("#decision").fill("Decisión experimental");
  await $('[data-act^="decide:"]').click();
  await page.reload();await $(".marked.thread").waitFor();
  assert.match(await $(".noteRow").innerText(),/Decidida/);
  await button("return").press("Enter");
  assert(await idea.evaluate(e=>e===document.activeElement));
  assert.deepEqual(await position(),before);
  await shot("return");
  await page.reload();await idea.waitFor();
  assert.deepEqual(await position(),before);
  if(!mobile) {
    const handle=$('[data-size=side]');
    const prior=await handle.getAttribute("aria-valuenow");
    await handle.press("ArrowLeft");
    assert.notEqual(await handle.getAttribute("aria-valuenow"),prior);
    await click("activity");await click("activity");
    assert.deepEqual(await position(),before);
  }
  if(mobile || width<1120&&mode!=="C")await click("menu");
  await click("product");await click("switch:1");
  await page.waitForURL(/product=1/);await idea.waitFor();
  assert.equal(await idea.inputValue(),"");
  assert.equal(await $(".noteRow").count(),0);
  await idea.fill("Texto aislado");
  if(mobile || width<1120&&mode!=="C")await click("menu");
  await click("product");await click("switch:0");
  await page.waitForURL(/product=0/);await idea.waitFor();
  assert.deepEqual(await position(),before);
  await click("survey");
  const event=page.waitForEvent("download");
  await click("export");
  const file=await (await event).path();
  const json=fs.readFileSync(file,"utf8");
  assert(!/privada|incompleta|línea|aislado|Decisión|Observación de prueba/.test(json));
  assert(json.includes("Comentario de prueba")&&json.includes("focus-restored"));
  const stats=JSON.parse(json).results.find(item=>item.mode===mode).lastMeasurement;
  assert(stats.actions>=10 && stats.compareMs>=stats.openMs && stats.returnMs>=stats.compareMs);
  await click("done");
  if(zoom) {
    await zoomContext.close();
    fs.rmSync(tmp,{recursive:true});
  }else await page.close();
  console.log("PASS",mode,width,height,dark?"dark":"light",zoom?"200%":"");
}
async function isolation(browser) {
  const page=await browser.newPage({viewport:{width:1440,height:900}});
  page.setDefaultTimeout(5000);
  const click=act=>page.locator('[data-act="'+act+'"]:visible').first().click();
  const idea=page.locator("#idea");
  await page.goto(base);
  for(const mode of "ABC"){
    await click("mode:"+mode);
    await idea.waitFor();
    assert.equal(await idea.inputValue(),"");
    await idea.fill("Idea "+mode);
    await click("survey");await click("done");
  }
  await click("free");await idea.waitFor();
  await idea.fill("Libre");
  await click("settings");await click("swap");await click("move:2");await page.locator('dialog [data-act=tree]').click();await click("close");
  const left=()=>page.locator("aside").evaluate(e=>e.getBoundingClientRect().left);
  assert(await left()<300);
  await click("open:1");await click("return");
  assert(await left()<300);
  await click("settings");await click("reset");await click("close");
  assert(await left()>900);
  assert.equal(await idea.inputValue(),"Libre");
  await click("mode:A");await idea.waitFor();
  assert.equal(await idea.inputValue(),"Idea A");
  await page.close();
  console.log("PASS isolation and customization");
}
(async()=>{
  const browser=await (process.env.WEBKIT?webkit:chromium).launch();
  try{
    if(out)fs.mkdirSync(out,{recursive:true});
    for(const args of [["A",1440,900],["B",1512,982,true],["C",1280,800],["A",1024,768],["B",390,844,true],["C",320,640],["A",720,450,false,!process.env.WEBKIT]]) {
      if(!process.env.WIDTH||process.env.WIDTH.split(",").includes(String(args[1])))await run(browser,...args);
    }
    await isolation(browser);
    assert.deepEqual(errors,[]);
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
