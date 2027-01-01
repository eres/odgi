# Open Design Governance Initiative (ODGI)

Our goal is for independent designers and small teams to build their own design governance practice in a repository they control. They choose the principles, decide who can challenge a change and keep the reasons behind decisions when they switch tools.

Ernesto Espinoza (ERES) founded ODGI to help people shape what they build with AI. The initiative starts from his conviction that creativity is a common good. People should be able to bring their judgment, experience and imagination to the products they make together. [Founder’s manifesto](MANIFESTO.md)

ODGI is an open protocol and a local toolkit for governing design decisions. Experienced designers, design leads and people responsible for design quality can build a **Design Governance Framework (DGF)** around their own products. No account, AI service or network connection is required for local work.

[Base DGF v0.1](docs/practice/base-dgf.md) supplies a method and eight empty collections. Name a Global DGF for criteria you want to share across products. Give each product its own Product DGF for local choices, evidence and lessons. Start with `odgi dgf schema` in an initialized project. [Use the CLI with an agent](docs/practice/base-dgf.md#agent-workflow).

Use the installed **[Products and initiatives Workspace](docs/practice/initiatives.md)** with `odgi workspace`. Start locally or authorize an existing folder. Return to one objective, its sources and an unfinished draft. [Workspace intelligence](docs/practice/routing.md) covers native retrieval, local generation and optional provider setup.

## What changes when development speeds up

AI can help a team implement an idea quickly. A small change can also break a promise to someone using the product before the team notices. And a plausible AI suggestion can become the default before anyone has had time to frame the problem, offer a different direction or raise an objection.

ODGI has two equally important purposes.

- **Preserve design quality.** Make it easier to see when a change alters the experience people depend on and give the team evidence it can act on.
- **Protect and expand human creative agency.** Give people room to originate ideas, choose when to invite advice, question or interrupt it, and make and contest decisions together.

## What ODGI has built

**ODGI Core v0.4** is an experimental protocol, a set of rules different tools can implement. It describes how one tool can handle optional advice and human decisions, and how tools can share selected history while each retains its own decision authority. The host supplies and checks its own product quality rules. This release includes the written specification, schemas and runnable checks for 28 example cases. [Core specification](protocol/ODGI-CORE-v0.4.md) · [Architecture](ARCHITECTURE.md)

## Start your own project

From a trusted checkout or extracted distribution of [eres/odgi](https://github.com/eres/odgi),
use Python 3.9+ on a local Mac or Linux account. No package download, account with
a provider or AI model is required. Use a new install path.

```sh
python3 -B package.py
mkdir -p "$HOME/.local/bin"
python3 -B install.py "$HOME/.local/bin/odgi"
export PATH="$HOME/.local/bin:$PATH"
mkdir ../my-catalogue && cd ../my-catalogue
odgi init --name catalogue --dry-run
odgi init --name catalogue --yes
```

Open your project in a browser with `odgi ui`. On macOS you can also use
[Open-ODGI.command](Open-ODGI.command) to choose a folder. The workspace and
CLI share the same files, decisions and holds. [Quickstart and recovery](WORKSPACE.md)
· [Fictional walkthrough](SELF-GOVERNANCE.md)

![Local design workspace for a fictional lettering workshop](screenshots/overview-1440.png)

Or edit governance/Principles.md, then try a change and an objection.

```sh
odgi decision add browse governance/Principles.md "Allow guest access" "No account required"
odgi decision challenge browse "Verify portrait permissions"
odgi status
odgi history --markdown
```

**ODGI CLI** keeps decisions, evidence references and holds between sessions.
**ODGI Starter** is its optional setup flow. Run `odgi init` for prompts or map
your own files without moving them. You remain responsible for verifying people,
consent and authority. Keep custody on an exclusive account and away from agents.

- [Five-minute project exercise, commands, recovery and removal](CLI.md)
- [Starter and custom practices](STARTER.md) · [Optional advisers](ADVISERS.md)
- [Independent Core implementation](INTEROP.md) · [Roadmap](ROADMAP.md)
- [First use, limitations and evaluation kit](EVALUATION.md) · [Review record](MISSION.md)

## Bicycle, the first experimental reference implementation

In Bicycle’s fictional seed library, previewing a packet should leave the stock unchanged. A scripted adviser suggests reserving it immediately to save a step. You can test the shortcut, choose a different direction, or design without inviting advice. You can also see what happens when a volunteer’s objection puts a decision on hold.

Bicycle implements the protocol in Python. Its interface illustrates one way to surface these choices. Adopters can design their own interfaces. The experiment uses fictional people, scripted advice and one local decision. Whether people gain creative freedom in practice and whether separately developed tools agree remain research questions. [Public roadmap](ROADMAP.md)

## Discuss how to build a design practice

These optional drafts use fictional examples and leave the current pilot unchanged.

- [Design principles](docs/practice/design-principles.md) — distinguish commitments, guidelines and observations.
- [Design governance](docs/practice/authority-and-scope.md) — decide which shared commitments apply and who can change them.
- [Design intelligence](docs/practice/design-intelligence.md) — start from intent, investigate an existing design or evaluate a change.

## Explore, reproduce and contribute

- **Explore in your browser.** The guided replay lets you choose paths through recorded Bicycle runs. It needs only a browser. The HTML and transcript are also available for offline use. [Open Bicycle in your browser](https://eres.github.io/odgi/) · [Local replay](Bicycle.html) · [Transcript](TRANSCRIPT.md)
- **Run the reference implementation.** From the extracted distribution with Python 3.9 or later, run the commands below and open the loopback address that the last command prints. The executable lets you try actions in your own order. [Quickstart and expected results](QUICKSTART.md) · [Source entry point](cli.py) · [Test another implementation](DRIVER.md)
- **Contribute.** Try a fictional counterexample, describe where a choice is unclear, or document an access barrier. Code contribution intake is still being organized. [Contribution guide](CONTRIBUTING.md) · [Governance](GOVERNANCE.md)

```sh
python3 -B conformance.py
python3 -B test_bicycle.py
python3 -B demo.py
```

This repository uses Apache License 2.0. [License](LICENSE) · [Attribution](NOTICE) · [Provenance](PROVENANCE.md)
