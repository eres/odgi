"use strict";
const byId = id => document.getElementById(id);
const write = (id, text) => { byId(id).textContent = text; };
const selected = () => document.querySelector("input:checked").value;

function showBasis() {
  write("basis", selected() === "cancel" ?
    "Basis · Visitors need a reversible preview." : "Basis · Preview must leave stock unchanged.");
}
document.querySelector("fieldset").addEventListener("change", showBasis);

// A longer status or a newly displayed decision can move a focused control.
function keepFocusVisible() {
  const target = document.activeElement;
  if (!target.matches("button, input, summary")) return;
  const box = target.getBoundingClientRect();
  const bar = byId("status");
  const top = getComputedStyle(bar).position === "sticky" && box.top < bar.getBoundingClientRect().bottom
    && target.closest("main") ? bar.getBoundingClientRect().bottom : 0;
  if (box.top < top + 6 || box.bottom > innerHeight - 6) {
    target.scrollIntoView({block: "center"});
  }
}
// Pointer focus arrives before the click. Moving the control then loses the release.
document.addEventListener("focusin", event => {
  if (event.target.matches(":focus-visible")) keepFocusVisible();
});

// Keep all refusal paths usable. A prompt is never a grant or an automatic send.
function showOptions(s) {
  const status = s.turn?.status;
  let next = "invite";
  let hint = "Invite to see the question privately.";
  if (s.holds) {
    next = "";
    hint = "Paused by an objection. Independent review is needed before advice or a decision.";
  } else if (s.choice === "decided") {
    next = "";
    hint = "Decision recorded. Redirect to open a new comparison.";
  } else if (status === "ready") {
    next = "release";
    hint = "Review the question below. Send view shares it with the adviser. Interrupt keeps this question private.";
  } else if (status === "sent") {
    next = "reply";
    hint = "The adviser saw this question. Receive the reply or interrupt to block it.";
  } else if (status === "closed" && !s.advice) {
    // Exposure belongs to the scope. A later unsent question cannot retract an earlier one.
    const disclosure = s.exposure === "released"
      ? "The adviser already saw a question. Interrupt cannot take it back."
      : s.exposure === "none"
        ? "No question was shared."
        : "Delivery is uncertain. Treat the question as shared.";
    hint = disclosure + " This turn is closed to replies. Invite again for a new question.";
  } else if (s.advice) {
    next = "question";
    hint = "Challenge the advice or choose your own direction. The advice changed no stock.";
  } else if (s.turn) {
    hint = "Turn closed. Invite again to start a new question.";
  }
  write("guidance", hint);
  for (const button of document.querySelectorAll("#adviser + p ~ .actions button")) {
    if (!["invite", "release", "reply", "question", "pause"].includes(button.dataset.act)) continue;
    button.classList.toggle("primary", button.dataset.act === next);
    button.setAttribute("aria-describedby", "guidance");
  }
}

function render(s, reset) {
  showOptions(s);
  if (reset || !initialized) {
    document.querySelector(s.direction === "cancel" ? 'input[value="cancel"]' : "#direction").checked = true;
    initialized = true;
  }
  showBasis();
  write("stock", s.stock);
  write("order", s.pending ? "Preview pending" : s.confirmed ? "One packet reserved" : "No pending request");
  write("finding", "Inventory check · " + s.finding);
  write("test", s.test || "");
  write("prompt", s.question ? "Your question · " + s.question : "No active question.");
  write("answer", s.advice ? "Simulated advice · " + s.advice :
    "Advice is optional. It cannot reserve a packet or decide for you.");
  const turn = s.turn ? "Turn " + s.turn.id + " " + s.turn.status : "No turn";
  write("turn", turn + " · Prior exposure " + s.exposure);
  write("standing", (s.choice === "open" ? "Open" : "Decided") +
    " · " + s.holds + " protected objection" + (s.holds === 1 ? "" : "s"));
  write("decision", s.decision ? s.decision.choice + " " + s.decision.basis : "");
  const history = byId("historyText");
  history.replaceChildren();
  for (const item of s.history) {
    const p = document.createElement("p");
    p.textContent = item.source + " → " + item.audience + " · " + item.standing + ". " +
      item.view.entries.map(entry => [entry.text, entry.basis].filter(Boolean).join(" ")).join(" ");
    history.append(p);
  }
  write("data", s.history.length ? JSON.stringify(s.history, null, 2) : "No current exchange.");
  write("revision", "Core revision " + s.revision);
  byId("empty").hidden = s.log.length > 0;
  byId("log").replaceChildren(...s.log.map(message => {
    const li = document.createElement("li");
    li.textContent = message;
    return li;
  }));
  if (reset || s.log.length) {
    write("status", reset ? "New exercise. Three packets available. No active turn." :
      "Step " + s.log.length + " · " + s.log[s.log.length - 1]);
  }
  keepFocusVisible();
}

let initialized = false;
let queue = Promise.resolve();
function update(name) {
  const request = name && {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({name, direction: selected()})
  };
  queue = queue.then(async () => {
    const response = await fetch(name ? "/act" : "/state", request || {});
    if (!response.ok) throw new Error();
    render(await response.json(), name === "reset");
  }).catch(() => write("status", "No acknowledgment. Check the local server and reload to review the result."));
}
document.querySelectorAll("[data-act]").forEach(button => {
  button.addEventListener("click", () => update(button.dataset.act));
});
update();
