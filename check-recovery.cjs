// Exercise the installed API and actual private checkpoints. Only capture and
// Whisper are simulated. Each constant PCM sample selects one scripted outcome.
module.exports = async function recovery(browser, session, home, cli) {
  const assert = require("node:assert/strict");
  const fs = require("node:fs"), path = require("node:path");
  const root = path.join(home,"speech");
  fs.mkdirSync(root);
  cli(root,"create","speech");
  const fake = path.join(home,"recognizer");
  fs.writeFileSync(fake,`#!/usr/bin/env python3
import sys, time, wave
with wave.open(sys.argv[sys.argv.index("-f")+1]) as f:
    code = f.readframes(1)[0]
if code == 2:
    sys.exit(1)
if code == 4:
    time.sleep(.4)
print({1:"first", 3:"third", 4:"slow"}[code])
`,{mode:0o700});
  const options = {ODGI_WHISPER_BIN:fake, ODGI_WHISPER_MODEL:fake};
  const {url} = await session(root,options);
  const page = await browser.newPage();
  page.setDefaultTimeout(8000);
  let submits = 0;
  page.on("request", req=>{
    if (req.method()==="POST" && !["state","interaction","voice"].includes(req.postDataJSON().action)) submits++;
  });
  await page.addInitScript(()=>{
    Object.defineProperty(navigator,"clipboard",{value:{writeText:async text=>{window.copied=text;}}});
    window.AudioContext = class {
      audioWorklet = {addModule:async()=>{}};
      resume() {}
      close() { window.closedAudio = true; return Promise.resolve(); }
      createMediaStreamSource() { return {connect:()=>({connect(){}})}; }
    };
    window.AudioWorkletNode = class {
      constructor() {
        window.probe = this;
        this.port = {postMessage:()=>queueMicrotask(()=>this.port.onmessage({data:null}))};
      }
    };
    Object.defineProperty(navigator,"mediaDevices",{value:{getUserMedia:async()=>{
      window.stoppedAudio = window.closedAudio = false;
      window.track = {stop(){ window.stoppedAudio=true; }};
      return {getAudioTracks:()=>[track],getTracks:()=>[track]};
    }}});
    window.prepareField = async () => {
      DGF.configure(await DGF.read());
      window.targetField = document.body.appendChild(document.createElement("textarea"));
      targetField.value="left  right";
      targetField.focus();
      targetField.setSelectionRange(5,5);
    };
    window.segment = code=>{
      for (let i=0;i<80;i++) probe.port.onmessage({data:new Int16Array(4000).fill(code)});
    };
  });
  const begin = async codes=>page.evaluate(async codes=>{
    await DGF.start(targetField);
    for(const code of codes) segment(code);
  },codes);
  const finished = async()=>{
    await page.waitForFunction(()=>window.stoppedAudio && window.closedAudio);
    await page.waitForFunction(async()=>{
      const response=await api("voice",{op:"list"});
      return response.scope !== undefined;
    });
  };
  const recorded = async()=>{
    const response=await page.waitForResponse(r=>r.request().method()==="POST" &&
      r.request().postDataJSON().op==="segment");
    assert.equal(response.status(),200);
    await response.finished();
  };
  const review=page.locator("[data-dictation-recovery]");
  const read=()=>page.evaluate(()=>targetField.value);
  const items=()=>page.evaluate(async()=>(await api("voice",{op:"list"})).items);
  async function expectText(text) {
    await review.locator("pre").waitFor({state:"attached"});
    assert.equal(await review.locator("pre").textContent(),text);
  }
  async function choose(name) {
    await review.locator("summary").click();
    await review.getByRole("button",{name}).click();
    await review.waitFor({state:"detached"});
  }
  try {
    await page.goto(url);
    await page.evaluate(()=>prepareField());
    await begin([1,2]);
    await finished();
    await expectText("first");
    assert.match(await review.textContent(),/Incomplete/);
    assert.equal(await read(),"left  right");
    await review.locator("summary").click();
    await review.getByRole("button",{name:"Copy"}).click();
    await page.waitForFunction(()=>window.copied==="first");
    await review.locator("summary").click();
    await choose("Insert at cursor");
    assert.equal(await read(),"left first right");
    await page.waitForFunction(async()=>!(await api("voice",{op:"list"})).items.length);
    await page.evaluate(()=>DGF.recover(targetField));
    assert.equal(await review.count(),0);

    await begin([4,3,2]);
    await finished();
    await expectText("slow third");
    await choose("Discard");
    await begin([2]);
    await finished();
    assert.deepEqual(await items(),[]);
    await begin([1,0,3]);
    await page.evaluate(()=>DGF.stop());
    await page.waitForFunction(()=>targetField.value.includes("first third"));
    await finished();

    await begin([4]);
    await page.evaluate(()=>{ DGF.stop(); targetField.value="human edit"; });
    await finished();
    await expectText("slow");
    assert.match(await review.textContent(),/Complete/);
    assert.equal(await read(),"human edit");
    await choose("Discard");

    for (const fault of ["disconnect","focus","remove","reload","cancel","switch"]) {
      if (fault==="remove" || fault==="reload") await page.evaluate(()=>prepareField());
      await Promise.all([recorded(),begin([1])]);
      await page.evaluate(async fault=>{
        if (fault==="cancel") await DGF.cancel();
        if (fault==="disconnect") track.onended();
        if (fault==="focus") document.body.appendChild(document.createElement("input")).focus();
        if (fault==="remove") targetField.remove();
        if (fault==="switch") {
          const state = await DGF.read();
          await DGF.change(state,"identity",{instance:"studio",name:"Studio"});
        }
      },fault);
      if (fault==="reload") {
        await page.reload();
        await page.evaluate(()=>prepareField());
        await page.waitForFunction(async()=>(await api("voice",{op:"list"})).scope);
      } else await finished();
      if (fault==="cancel") {
        assert.deepEqual(await items(),[]);
        continue;
      }
      if (fault==="switch") {
        assert.equal(await review.count(),0);
        assert.deepEqual(await items(),[]);
        await page.evaluate(async()=>DGF.change(await DGF.read(),"identity",{useDefault:true,name:"speech"}));
      }
      if (fault==="remove") await page.evaluate(()=>prepareField());
      await page.evaluate(()=>DGF.recover(targetField));
      await expectText("first");
      await choose("Discard");
    }
    assert.equal(submits,0);
    console.log("PASS ordered partial recovery, restart, delayed edit, interruption, reload, isolation and discard");
  } finally { await page.close(); }
};
