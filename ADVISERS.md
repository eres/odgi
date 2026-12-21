# Invite a second opinion

Advice is disabled initially. You can use every decision, evidence and history
command without it. To try a **scripted** opinion on an open door proposal,
with no holds, run these steps at the project root.

```sh
odgi adviser list
odgi adviser configure fiction
odgi adviser test
odgi advise prepare door 'Who could lose access?'
# Inspect the preview. Use its authorize value in place of CODE.
odgi advise send door 'Who could lose access?' --authorize CODE --non-retaining
odgi advise cancel
odgi adviser configure off
```

Test checks local settings and credential availability only. Prepare displays the
destination, model, credential use and entire application payload. Only the typed
question goes into the model context. No automatic repository discovery occurs.
Use plain, short, nonsensitive text. Shell history, arguments and terminal output
can survive. Treat replies as untrusted suggestions. Ignore, cancel, or use
decision revise to redirect. Only the human workflow changes a decision.

## Optional HTTP adapters

These examples configure only. Supply a model you already have and an exact
service URL you trust. No model is downloaded or selected for you.

```sh
odgi adviser configure ollama --url http://127.0.0.1:11434/api/generate --model MODEL
odgi adviser configure compatible --url https://service.example.invalid/v1/chat/completions --model MODEL --use-key
```

The last setting replaces the previous one. Use --use-key only with compatible
HTTPS. Supply ODGI_ADVISER_KEY through your private process environment just
for that endpoint. Clear it before switching. Never put keys in URLs, models,
documents or commands. HTTP is limited to literal 127.0.0.1. A local service
can forward requests. Verify who operates it, including any downstream model.
HTTPS uses the interpreter's default trust store. No redirect, retry or proxy
discovery. Configure --timeout in seconds (1–60, default 10) for socket operations.
This is not a total deadline for DNS or slow streams.

Repeat prepare and send only if authorized to disclose this exact payload now,
including to any downstream service. Independently check the destination, audience,
consent, non-retention, model, costs and any credentials. --non-retaining attests
that check. ODGI cannot verify provider behavior. Sending can incur fees.
Use no provider if those checks cannot be made. A loopback server is sufficient
for the automated tests. Neither a live model nor hosted service was exercised.

## Interrupt and recover

A preview lasts five minutes. Cancel before sending to invalidate the code.
After invocation another terminal can run `odgi advise cancel` in the same folder.
The authorized connection can expose network metadata even before sending.
Setup runs outside the lock. A fresh check after connection blocks a cancelled
request before sending its body. The request write itself is serialized. Cancellation may wait for that write.
It closes local admission while awaiting a reply. It cannot undo disclosure or
stop remote processing. Changing the provider, starting another preview,
changing a decision or resetting the product check also invalidates the turn.
After a crash inspect adviser list. Possible means delivery is uncertain, even
if the request failed before reaching the service. Never assume it is safe to
resend. A consumed turn cannot be sent again. No automatic retry occurs.

This is an optional project interface, separate from Core's command endpoint
and its exact release envelope. The account trusts its clock and checks model
identity outside the tool. Only settings, nonce, time, phase and last exposure
are kept for advice. No prompt or reply enters the journal or custody file.

## Extend

In odgi/advice.py implement body(model, question) and text(response), register
the class in ADAPTERS, constrain its destination in settings and add a loopback
test in test_advice.py. Rebuild with install.py after reviewing and refreshing
the distribution inventory. Adapters are trusted source code. Do not load code
from project files. Keep the single transport boundary, JSON-only text replies,
single-use authorization and interruption tests. Never execute tool requests.

Some local models spend the whole socket timeout thinking. With a compatible
Ollama model, explicitly add `--direct --timeout 60` to the configuration to
include `"think": false` in the preview and authorized body. An unsupported
option can cause a refusal. Never retry an uncertain send automatically.
Verify the local daemon, installed weights, active runner and model identity
independently. A local address alone proves nothing about forwarding or logs.
A synthetic transport benchmark cannot authorize the ordinary project workflow.
