// Real worklet and loopback lease, Chromium synthetic microphone, stub recognizer.
module.exports = async function interaction(browser, session, home, cli) {
  const assert = require("node:assert/strict");
  const root = require("node:path").join(home,"fiction");
  require("node:fs").mkdirSync(root);
  cli(root,"create","fiction");
  const page = await browser.newPage({permissions:["microphone"]});
  const {url} = await session(root);
  await page.route("**/api", route => {
    const data = route.request().postDataJSON();
    if(data.action==="voice" && data.op==="segment"){
      assert(data.audio.length>0);
      return route.fulfill({json:{text:"idea"}});
    }
    return route.continue();
  });
  await page.goto(url);
  await page.evaluate(async()=>{
    const state = await DGF.change(await DGF.read(),"preferences",{shortcut:"J"});
    DGF.configure(state);
    window.editorProbe = document.body.appendChild(document.createElement("textarea"));
    window.composer = DGF.bind(editorProbe,state);
    editorProbe.focus();
  });
  await page.keyboard.type("A B");
  await page.evaluate(async()=>{
    await composer.cancel();
    await composer.recover();
    editorProbe.setSelectionRange(1,1);
  });
  const toggle = () => page.keyboard.press("Control+Shift+j");
  await toggle();
  await page.getByText(/Recording locally/).waitFor();
  await page.waitForTimeout(750);
  await toggle();
  await page.waitForFunction(()=>editorProbe.value==="Aidea B");
  assert.equal(await page.evaluate(async()=>(await composer.review()).text),"Aidea B");
  await toggle();
  await page.getByText(/Recording locally/).waitFor();
  await page.evaluate(()=>editorProbe.remove());
  await page.getByText(/Recording locally/).waitFor({state:"detached"});
  await page.waitForFunction(async()=>{
    try {
      const lease=await api("voice",{op:"start"});
      await api("voice",{op:"end",...lease});
      return true;
    } catch { return false; }
  });
  await page.close();
  console.log("PASS keyboard draft, recovery, synthetic recording, insertion and detached field");
};
