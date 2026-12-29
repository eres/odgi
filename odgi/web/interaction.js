"use strict";
// Optional bindings for any composition. The host owns review and confirmation.
window.DGF = (() => {
  const prompt = "Escribe una idea o pregunta.";
  const read = () => api("interaction");
  const change = ({product, version}, op, fields = {}) =>
    api("interaction", {...fields, product, version, op}).then(s=>{ configure(s); return s; });
  const voice = (op, args = {}) => api("voice", {...args, op});
  let current, shortcut = "", language = "es";

  const bindings = new WeakMap();
  function bind(field, state, slot = "idea", onError = feedback) {
    if (bindings.has(field) || field.value) throw Error("Bind an empty, unused field.");
    configure(state);
    field.placeholder = prompt;
    let last = state, queue = Promise.resolve(state);
    const display = snapshot => {
      const draft = snapshot.context.drafts[slot];
      field.value = draft?.text ?? "";
      return draft?.files ?? [];
    };
    let files = display(state);
    function save(op = "draft") {
      const args = {slot, text:field.value, files:files.join("\n")};
      queue = (op === "draft" ? queue.catch(() => last) : queue).then(s => change(s, op, args))
        .then(s => last = s);
      queue.catch(e => onError(e.message, true));
      return queue;
    }
    const input = () => save();
    field.addEventListener("input", input);
    async function restore(op) {
      const was = field.readOnly;
      field.readOnly = true;
      try { files = display(await save(op)); }
      finally { field.readOnly = was; }
    }
    const composer = {
      scope:state.scope,
      cancel: () => restore("cancel"), recover: () => restore("recover"),
      reference: names => { files = [...names]; return save(); },
      review: async () => (await queue).context.drafts[slot],
      detach: () => {
        if (current?.field === field) current.interrupt();
        hide();
        field.removeEventListener("input", input);
        bindings.delete(field);
      }
    };
    bindings.set(field,composer);
    return composer;
  }

  function eligible(field) {
    return (!bindings.has(field) || bindings.get(field).scope === scope) &&
      field?.matches("textarea,input[type=text],input:not([type])") &&
      !field.disabled && !field.readOnly && field.isConnected;
  }

  // Only show recovery beside the current editable control. Never auto-replay it.
  let panel, epoch = 0, closing = Promise.resolve(), scope;
  function hide() {
    epoch++;
    panel?.remove();
    panel = null;
  }
  const inserted = new WeakMap();
  function insert(field, item, cursor) {
    const {text,id} = item;
    if (id) {
      if (!inserted.has(field)) inserted.set(field,new Set());
      if (inserted.get(field).has(id)) throw Error("Already inserted.");
      inserted.get(field).add(id);
    }
    field.setRangeText(text, cursor, cursor, "end");
    field.dispatchEvent(new Event("input",{bubbles:true}));
  }
  const discard = ({id,scope,text,claim}) => voice("discard",{id,scope,text,claim});
  async function claim(item) {
    if (item.id) {
      const {id,scope,text,claim} = item;
      Object.assign(item,await voice("claim",{id,scope,text,claim}));
    }
  }
  function offer(field, item, offset) {
    const box = document.createElement("details");
    box.dataset.dictationRecovery = "";
    const label = document.createElement("summary");
    label.textContent = item.complete ? "Complete dictation · review" : "Incomplete dictation · review";
    const words = document.createElement("pre");
    words.textContent = item.text;
    box.append(label, words);
    function button(title, action) {
      const control = document.createElement("button");
      control.type = "button";
      control.textContent = title;
      control.onclick = async () => {
        if (box.inert) return;
        box.inert = true;
        try { await action(); }
        catch (error) { feedback(error.message, true); }
        finally { box.inert = false; }
      };
      box.append(control);
    }
    if (!inserted.get(field)?.has(item.id)) button("Insert at cursor", async () => {
      if (current || !eligible(field)) throw Error("Choose an editable field.");
      const prior = field.value;
      const cursor = offset?.value === prior ? offset.cursor : field.selectionStart;
      // Check freshness before insertion. Keep a copy if focus, scope or text changed.
      await claim(item);
      if (!box.isConnected || !eligible(field) || current || field.value !== prior)
        throw Error("Refresh and review the current text.");
      insert(field, item, cursor);
      box.remove();
      await bindings.get(field)?.review();
      if (item.id) await discard(item);
    });
    button("Copy", () => navigator.clipboard.writeText(item.text));
    button("Discard", async () => {
      if (item.id) await discard(item);
      box.remove();
    });
    if (!panel) {
      panel = document.createElement("div");
      field.after(panel);
    }
    panel.append(box);
  }
  async function recover(field) {
    if (current || !eligible(field)) return;
    hide();
    const generation = epoch;
    const result = await voice("list");
    if (generation !== epoch || current || !eligible(field) || result.scope !== scope) return;
    for (const item of result.items || []) offer(field,item);
  }

  async function start(field, lang = language, report = feedback) {
    if (current || !eligible(field)) throw Error("Choose an available text field.");
    hide();
    const generation = epoch;
    const session = current = {field};
    const original = field.value, cursor = field.selectionStart;
    let edited = false;
    const manual = () => { edited = true; };
    field.addEventListener("input", manual);
    let lease, stream, context, node, pending = 0, stopped = false, ended = false;
    let chain = Promise.resolve(), samples = [], length = 0, sequence = 0, parts = [];
    const indicator = document.createElement("span");
    indicator.setAttribute("role","status");
    field.after(indicator);
    const guard = () => {
      if (document.hidden || !eligible(field) || !indicator.isConnected ||
          !field.getClientRects().length || !indicator.getClientRects().length) session.interrupt();
    };
    const moved = event => { if (event.target !== field) session.interrupt(); };
    const observer = new MutationObserver(guard);
    const release = () => {
      stream?.getTracks().forEach(t => t.stop());
      if (context && context.state !== "closed") context.close().catch(()=>{});
    };
    function finish(error, cancel = false) {
      if (ended) return closing;
      ended = true;
      release();
      clearTimeout(session.timeout);
      observer.disconnect();
      field.removeEventListener("input",manual);
      document.removeEventListener("visibilitychange", guard);
      document.removeEventListener("focusin", moved);
      indicator.remove();
      const text = parts.join(" ");
      const item = {...lease,text,complete:!error};
      current = null;
      closing = (async()=>{
        try {
          if (lease) await voice("end",{ticket:lease.ticket,cancel,complete:!error && !cancel});
          if (cancel) return;
          if (error) report(error.message + (text ? " Review incomplete dictation." : ""),true);
          if (generation !== epoch || !eligible(field) || !text) return;
          if (!error && !edited && field.value === original && !document.hidden) {
            await claim(item);
            if (generation !== epoch || !eligible(field) || document.hidden) return;
            if (field.value !== original) return offer(field,item);
            insert(field,item,cursor);
            await bindings.get(field)?.review();
            if (item.id) await discard(item);
          } else {
            offer(field,item,{value:original,cursor});
          }
        } catch (e) {
          report(e.message + " Check local dictation recovery.",true);
          if (!cancel && text && generation === epoch && eligible(field)) offer(field,item);
        }
      })();
      return closing;
    }
    function send() {
      if (!length || ended) return;
      if (++pending > 3) return finish(Error("Transcription fell behind."));
      let bytes = "";
      for (const chunk of samples) bytes += String.fromCharCode(...new Uint8Array(chunk.buffer));
      samples = []; length = 0;
      chain = chain.then(async () => {
        if (ended) return;
        const result = await voice("segment",{ticket:lease.ticket,language:lang,
          sequence:String(sequence++),audio:btoa(bytes)});
        pending--;
        if (!ended && result.text) parts.push(result.text);
      }).catch(e=>finish(e));
    }
    session.cancel = () => finish(null,true);
    session.interrupt = () => finish(Error("Recording interrupted."));
    session.stop = () => {
      if (stopped || ended) return;
      if (!node) return session.interrupt();
      stopped = true;
      indicator.textContent = "Transcribing locally · Esc to discard";
      node.port.postMessage("flush");
      session.timeout = setTimeout(session.interrupt,5000);
    };
    try {
      indicator.textContent = "Starting microphone · Esc to discard";
      observer.observe(document.body,{subtree:true,childList:true,attributes:true});
      document.addEventListener("visibilitychange", guard);
      document.addEventListener("focusin", moved);
      guard();
      if (ended) return;
      context = new AudioContext({sampleRate:16000});
      await context.resume();
      await closing;
      if (ended) return;
      if (!scope) configure(await read());
      if (ended) return;
      lease = await voice("start", {scope});
      if (ended) return voice("end",{ticket:lease.ticket});
      session.timeout = setTimeout(()=>finish(Error("Microphone permission timed out.")),60000);
      stream = await navigator.mediaDevices.getUserMedia({audio:true});
      if (ended) return release();
      stream.getAudioTracks()[0].onended = () => finish(Error("Microphone disconnected."));
      await context.audioWorklet.addModule("/pcm.js");
      if (ended) return;
      clearTimeout(session.timeout);
      node = new AudioWorkletNode(context,"pcm");
      node.onprocessorerror = session.interrupt;
      node.port.onmessage = async ({data}) => {
        if (ended) return;
        if (data) {
          samples.push(data);
          length += data.length;
          if (length >= 320000) send();
          return;
        }
        clearTimeout(session.timeout);
        release();
        send();
        await chain;
        if (!ended) await finish();
      };
      context.createMediaStreamSource(stream).connect(node).connect(context.destination);
      indicator.textContent = "Recording locally · repeat shortcut to stop · Esc to discard";
    } catch (e) { await finish(e); }
  }
  function configure(state) {
    if (scope && scope !== state.scope) {
      hide();
      current?.interrupt();
    }
    scope = state.scope;
    shortcut = state.personal.shortcut;
    language = state.personal.language;
  }
  document.addEventListener("focusin", event=>{
    if (!current && eligible(event.target) && scope)
      recover(event.target).catch(e=>feedback(e.message,true));
  });
  document.addEventListener("keydown", event => {
    if (event.repeat || event.isComposing || event.defaultPrevented) return;
    if (current && event.key === "Escape") {
      event.preventDefault();
      event.stopImmediatePropagation();
      current.cancel();
    } else if (shortcut && event.ctrlKey && event.shiftKey && !event.altKey && !event.metaKey &&
               event.code === "Key"+shortcut && (current || eligible(event.target))) {
      event.preventDefault();
      if (current) current.stop();
      else start(event.target).catch(e=>feedback(e.message,true));
    }
  }, true);
  window.addEventListener("pagehide",()=>current?.interrupt());
  return {prompt, read, change, bind, configure, start, recover,
          stop:()=>current?.stop(), cancel:()=>current?.cancel()};
})();
DGF.read().then(DGF.configure).catch(()=>{}); // Uninitialized project
