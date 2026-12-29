"use strict";
// Optional bindings for any composition. The host owns review and confirmation.
window.DGF = (() => {
  const prompt = "Escribe una idea o pregunta.";
  const read = () => api("interaction");
  const change = ({product, version}, op, fields = {}) =>
    api("interaction", {...fields, product, version, op});
  const voice = (op, args = {}) => api("voice", {...args, op});
  let current, shortcut = "", language = "es";

  const bindings = new WeakSet();
  function bind(field, state, slot = "idea", onError = feedback) {
    if (bindings.has(field) || field.value) throw Error("Bind an empty, unused field.");
    bindings.add(field);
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
    return {
      cancel: () => restore("cancel"), recover: () => restore("recover"),
      reference: names => { files = [...names]; return save(); },
      review: async () => (await queue).context.drafts[slot],
      detach: () => { field.removeEventListener("input", input); bindings.delete(field); }
    };
  }

  function eligible(field) {
    return field?.matches("textarea,input[type=text],input:not([type])") &&
      !field.disabled && !field.readOnly && field.isConnected;
  }

  async function start(field, lang = language, report = feedback) {
    if (current || !eligible(field)) throw Error("Choose an available text field.");
    const session = current = {};
    const original = field.value, cursor = field.selectionStart;
    let ticket, stream, context, node, pending = 0, stopped = false, ended = false;
    let chain = Promise.resolve(), samples = [], length = 0, parts = [];
    const indicator = document.createElement("span");
    indicator.setAttribute("role","status");
    field.after(indicator);
    const guard = () => {
      if (document.hidden || !eligible(field) || !indicator.isConnected ||
          !field.getClientRects().length || !indicator.getClientRects().length) session.cancel();
    };
    const observer = new MutationObserver(guard);
    const release = () => {
      stream?.getTracks().forEach(t => t.stop());
      if (context && context.state !== "closed") context.close().catch(()=>{});
    };
    function finish(error) {
      if (ended) return;
      ended = true;
      release();
      if (ticket) voice("end",{ticket}).catch(()=>{});
      clearTimeout(session.timeout);
      observer.disconnect();
      document.removeEventListener("visibilitychange", guard);
      indicator.remove();
      current = null;
      if (error) report(error.message, true);
    }
    function send() {
      if (!length || ended) return;
      if (++pending > 3) return finish(Error("Transcription fell behind. Recording cancelled."));
      let bytes = "";
      for (const chunk of samples) bytes += String.fromCharCode(...new Uint8Array(chunk.buffer));
      samples = []; length = 0;
      chain = chain.then(async () => {
        if (ended) return;
        const result = await voice("segment",{ticket,language:lang,audio:btoa(bytes)});
        pending--;
        if (result.text) parts.push(result.text);
      }).catch(finish);
    }
    session.cancel = () => finish();
    session.stop = () => {
      if (stopped || ended) return;
      if (!node) return finish();
      stopped = true;
      indicator.textContent = "Transcribing locally · Esc to cancel";
      node.port.postMessage("flush");
      session.timeout = setTimeout(()=>finish(Error("Audio capture interrupted.")),5000);
    };
    try {
      indicator.textContent = "Starting microphone · Esc to cancel";
      observer.observe(document.body,{subtree:true,childList:true,attributes:true});
      document.addEventListener("visibilitychange", guard);
      guard();
      if (ended) return;
      context = new AudioContext({sampleRate:16000});
      await context.resume();
      if (ended) return;
      const lease = await voice("start");
      if (ended) return voice("end",lease);
      ticket = lease.ticket;
      session.timeout = setTimeout(()=>finish(Error("Microphone permission timed out.")),60000);
      stream = await navigator.mediaDevices.getUserMedia({audio:true});
      if (ended) return release();
      stream.getAudioTracks()[0].onended = () => finish(Error("Microphone disconnected."));
      await context.audioWorklet.addModule("/pcm.js");
      if (ended) return;
      clearTimeout(session.timeout);
      node = new AudioWorkletNode(context,"pcm");
      node.onprocessorerror = () => finish(Error("Recording interrupted."));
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
        if (ended) return;
        if (!eligible(field) || field.value !== original)
          return finish(Error("The field changed. Dictation discarded."));
        if (parts.length) {
          field.setRangeText(parts.join(" "), cursor, cursor, "end");
          field.dispatchEvent(new Event("input",{bubbles:true}));
        }
        finish();
      };
      context.createMediaStreamSource(stream).connect(node).connect(context.destination);
      indicator.textContent = "Recording locally · repeat shortcut to stop · Esc to cancel";
    } catch (e) { finish(e); }
  }
  function configure({personal}) {
    shortcut = personal.shortcut;
    language = personal.language;
  }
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
  window.addEventListener("pagehide",()=>current?.cancel());
  return {prompt, read, change, bind, configure, start,
          stop:()=>current?.stop(), cancel:()=>current?.cancel()};
})();
DGF.read().then(DGF.configure).catch(()=>{}); // Uninitialized project
