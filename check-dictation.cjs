// Deterministic AudioWorklet and recognizer faults, no real microphone.
const assert = require("node:assert/strict");
const {chromium} = require(process.env.ODGI_CHROME ? "playwright-core" : "playwright");

async function regression(browser) {
  const page = await browser.newPage();
  try {
    await page.setContent('<textarea>before after</textarea>');
    await page.evaluate(() => {
      window.feedback = message => { window.failure = message; };
      window.calls = 0;
      window.api = async (action, args) => {
        if (action === "interaction") return {personal:{},product:"book",context:{instance:"studio"}};
        if (args.op === "start") return {ticket:"trial"};
        if (args.op === "segment") {
          if (++calls === 2) throw Error("Whisper failed");
          return {text:"first"};
        }
        return {};
      };
      window.AudioContext = class {
        audioWorklet = {addModule:async()=>{}};
        resume() {}
        close() { return Promise.resolve(); }
        createMediaStreamSource() { return {connect:()=>({connect(){}})}; }
      };
      window.AudioWorkletNode = class {
        constructor() { window.worklet = this; this.port = {postMessage(){}}; }
      };
      const track = {stop(){ window.released = true; }};
      Object.defineProperty(navigator,"mediaDevices",{value:{getUserMedia:async()=>({
        getAudioTracks:()=>[track], getTracks:()=>[track]
      })}});
    });
    await page.addScriptTag({path:"odgi/web/interaction.js"});
    await page.evaluate(async()=>{
      const target = document.querySelector("textarea");
      target.focus();
      target.setSelectionRange(7,7);
      await DGF.start(target);
      for(let i=0;i<160;i++) worklet.port.onmessage({data:new Int16Array(4000)});
    });
    await page.waitForFunction(()=>window.released && calls===2);
    const result = await page.evaluate(()=>({
      original:document.querySelector("textarea").value,
      recovered:document.querySelector("[data-dictation-recovery]")?.textContent || "",
      failure:window.failure
    }));
    console.log(result);
    assert.equal(result.original, "before after");
    assert.match(result.recovered,/first/,"lost first successful segment after second failed");
  } finally { await page.close(); }
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.ODGI_CHROME});
  try { await regression(browser); } finally { await browser.close(); }
})().catch(error=>{console.error(error); process.exitCode=1;});
