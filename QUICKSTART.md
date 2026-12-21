# Bicycle · ODGI Core 0.4

For your own project use the [ODGI CLI five-minute exercise](CLI.md). This page covers the separate Bicycle demo.

A visitor previews one packet of blue flax. A simulated adviser proposes reserving it immediately to save a step. Test the idea, interrupt the adviser, protect a volunteer’s objection and let a second library read only the history you choose to share.

**Bicycle is an experimental reference implementation.** The examples are fictional. See [provenance and dependencies](PROVENANCE.md).

## Quickstart

For the guided replay, [open the website](https://eres.github.io/odgi/) or open [Bicycle.html](Bicycle.html) locally and use Tab and Enter to choose a path. Expand **See the Bicycle run** for the actions behind each scene. Use **Start again** to compare paths. The [text version](TRANSCRIPT.md) also works without a browser.

For the full exercise, unpack the ZIP and open a terminal in the extracted directory. To verify the distribution run `python3 -B package.py`. To make the same ZIP from the listed files, run `python3 -B package.py ../copy.zip` with an unused destination. Compare its SHA-256 with the original archive from your trusted source. Local checksums alone establish consistency, not authenticity.

Use a terminal with Python 3.9 or newer. Run these commands from the directory containing `conformance.py`. No install, account, model, database or network connection is needed. The browser option uses only loopback.

```sh
python3 -B conformance.py
python3 -B test_bicycle.py -v
python3 -B cli.py transcript
python3 -B demo.py
```

Open the printed `http://127.0.0.1:…/` address in one tab. Press Ctrl+C in the terminal to stop. Every tab on that port shares a single temporary exercise. Reset starts a new fictional exercise. For a terminal-only session, run `python3 -B cli.py play` and enter one action per line. End with `quit`.

Try these terminal actions one line at a time. The shortcut should fail on the copy, and the objection should block the attempted decision.

```text
preview
invite
release
reply
shortcut
redirect cancel
object
record
share
quit
```

The runner prints each trace and exits nonzero on a mismatch. A complete run ends with `Core 0.4 | 28/28 cases passed | 199 checks | 0 failed cases`. The `shortcut` case passes when the observer detects a failure. Inspect individual results with `python3 -B conformance.py --trace recourse --verbose`. The [driver contract](DRIVER.md) describes independent adapter testing.

## Try both paths

Use Tab and Shift+Tab to move, Space or Enter to activate buttons and the arrow keys to select a direction. The live status gives the last result. Activity keeps earlier results in order. Expand **Test authority and timing** and **Inspect shared fields** with Enter. [Readable transcript](TRANSCRIPT.md) covers both interruption orders and the admitted path.

1. **Design quality.** Preview, cancel, preview, confirm and confirm again. Watch stock read 3, 3, 3, 2, 2. Invite the adviser, send the question and receive the reply. Test the shortcut on an isolated copy. Its preview changes 3 to 2 too early. Question the advice, send the follow-up and receive a second reply. Neither answer changes the real exercise inventory.
2. **Agency.** Reset. Invite and interrupt before sending. Try sending anyway. Reset again, invite and send. Try a stale pause, then interrupt successfully. The first attempt failed and the adviser already saw the question. Select a direction, redirect and try a late reply. Invite again to see the revised brief. Try an agent decision. Only the human can record a choice.
3. **Recourse.** Raise an objection, redirect and try recording. A hold survives both actions. Try unsafe export, then exchange safe dissent. Simulate independent review to resolve the hold. The reviewer leaves the choice open. Record the selected direction yourself.
4. **Exchange.** Exchange the decision and inspect the two partial views. Library B receives a historical basis and returns an interpretation while its own choice stays open. No turn, permission, stock or decision power follows. Withdraw access to suppress current reads. Prior exposure cannot be recalled.

Try the separate reader process and a single real wire command.

```sh
python3 -B cli.py exchange | python3 -B reader.py seed.b
echo '{"v":"0.4","type":"command","scope":"seed.choice","key":"first","at":0,"body":{"op":"route","lane":"interpret"}}' | python3 -B cli.py command
```

The reader prints a historical import and a checked read. The single command starts at revision zero and returns `ok` at revision one. Use `cli.py driver` for stateful tests. The command example assumes the fictional maker and clock 10. `--caller adviser` lets you try a refusal.

## Scope of the result

The distribution includes the Core specification, both schemas and the original oracle under `protocol/`. The host implements ten operations on one serialized, in-memory choice. The reader independently implements recipient storage and lineage. It shares the wire decoder and schema with the host. Both were developed together. External replication is open.

The host trusts the local simulator to verify people, consent, mandate, scope, recipients and evidence. All supplied roles and checks are scripted. Advice is inert text. No real identity verification, durable crash recovery, remote revocation, spending, background agent or field study is provided. Use only fictional data on a trusted machine. Terminal output, browser activity and already disclosed views may survive outside the host. See [limits and open interpretations](DRIVER.md#limits-and-open-interpretations), [contribution guide](CONTRIBUTING.md) and [proposed governance](GOVERNANCE.md).
