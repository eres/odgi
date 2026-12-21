# Open Design Governance Initiative (ODGI)

Our goal is for independent designers and small teams to build their own design governance practice in a repository they control. They choose the principles, decide who can challenge a change and keep the reasons behind decisions when they switch tools.

Ernesto Espinoza (ERES) founded ODGI to help people shape what they build with AI. The initiative starts from his conviction that creativity is a common good. People should be able to bring their judgment, experience and imagination to the products they make together. [Founder’s manifesto](MANIFESTO.md)

## What changes when development speeds up

AI can help a team implement an idea quickly. A small change can also break a promise to someone using the product before the team notices. And a plausible AI suggestion can become the default before anyone has had time to frame the problem, offer a different direction or raise an objection.

ODGI has two equally important purposes.

- **Preserve design quality.** Make it easier to see when a change alters the experience people depend on and give the team evidence it can act on.
- **Protect and expand human creative agency.** Give people room to originate ideas, choose when to invite advice, question or interrupt it, and make and contest decisions together.

## What ODGI has built

**ODGI Core v0.4** is an experimental protocol, a set of rules different tools can implement. It describes how one tool can handle optional advice and human decisions, and how tools can share selected history while each retains its own decision authority. The host supplies and checks its own product quality rules. This release includes the written specification, schemas and runnable checks for 28 example cases. [Core specification](protocol/ODGI-CORE-v0.4.md) · [Architecture](ARCHITECTURE.md)

## Where we’re headed

[The roadmap](ROADMAP.md) follows one design decision from a local Markdown file to a second tool. **Core** defines how tools cooperate. The planned **ODGI CLI** will let people work with their own decisions from the terminal. **Starter** will help them set up a new project or use their existing files. The current `cli.py` runs the Bicycle experiment. The project workflow and optional model connections are planned work.

## Bicycle, the first experimental reference implementation

In Bicycle’s fictional seed library, previewing a packet should leave the stock unchanged. A scripted adviser suggests reserving it immediately to save a step. You can test the shortcut, choose a different direction, or design without inviting advice. You can also see what happens when a volunteer’s objection puts a decision on hold.

Bicycle implements the protocol in Python. Its interface illustrates one way to surface these choices. Adopters can design their own interfaces. The experiment uses fictional people, scripted advice and one local decision. Whether people gain creative freedom in practice and whether separately developed tools agree remain research questions. [Public roadmap](ROADMAP.md)

## Explore, reproduce and contribute

- **Explore in your browser.** The guided replay lets you choose paths through recorded Bicycle runs. It needs only a browser. The HTML and transcript are also available for offline use. [Open Bicycle in your browser](https://eres.github.io/odgi/) · [Local replay](Bicycle.html) · [Transcript](TRANSCRIPT.md)
- **Run the reference implementation.** From the extracted distribution with Python 3.9 or later, run the commands below and open the loopback address that the last command prints. The executable lets you try actions in your own order. [Quickstart and expected results](QUICKSTART.md) · [Source entry point](cli.py) · [Test another implementation](DRIVER.md)
- **Contribute.** Try a fictional counterexample, describe where a choice is unclear, or document an access barrier. Code contribution intake is still being organized. [Contribution guide](CONTRIBUTING.md) · [Governance](GOVERNANCE.md)

```sh
python3 -B conformance.py
python3 -B test_bicycle.py
python3 -B demo.py
```

ODGI Core v0.4 and Bicycle are released under Apache License 2.0. [License](LICENSE) · [Attribution](NOTICE) · [Provenance](PROVENANCE.md)
