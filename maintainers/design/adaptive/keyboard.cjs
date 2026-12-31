// Keyboard-only trial. No pointer events or scripted focus.
const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const base=process.env.TRIAL_URL || "http://127.0.0.1:3879/";
assert.match(base,/^http:\/\/127\.0\.0\.1:\d+\/$/);
(async()=>{
  const browser=await chromium.launch();
  try {
    const page=await browser.newPage({viewport:{width:1440,height:900}});
    const press=key=>page.keyboard.press(key);
    async function tabTo(selector) {
      for(let i=0;i<85;i++) {
        if(await page.evaluate(s=>document.activeElement?.matches(s),selector))return;
        await press("Tab");
      }
      throw Error("Unreachable "+selector);
    }
    const activate=async name=>{await tabTo('[data-act="'+name+'"]');await press("Enter");};
    await page.goto(base);
    await page.locator("#idea").waitFor();
    await tabTo("#idea");
    await page.keyboard.type("Idea original...");
    await press("Shift+ArrowLeft");
    await activate("open:0");
    await activate("both");
    await activate("mark");
    await activate("pin:1:thread");
    await tabTo("[name=text]");
    await page.keyboard.type("Nota de prueba");
    await tabTo("#annotation button");
    await press("Enter");
    await tabTo('[data-act^="discuss:"]');
    await press("Enter");
    await page.keyboard.type("Comentario");
    await press("Control+Enter");
    await activate("return");
    assert.deepEqual(await page.evaluate(()=>{
      const e=document.activeElement;
      return [e.id,e.value,e.selectionStart,e.selectionEnd];
    }),["idea","Idea original...",15,16]);
    assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage["odgi-eval-v1/0/A"]).events),[]);
    console.log("PASS keyboard-only open, compare, annotate, discuss, return and opt-out");
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
