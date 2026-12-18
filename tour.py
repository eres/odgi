"""Render an offline branching reading of real Bicycle runs, without a server."""
from html import escape
from pathlib import Path
import sys

from seed import Library

HERE = Path(__file__).resolve().parent

# Each scene replays a complete path from a new library. No alternate Core engine.
ASK = "preview invite"
SEND = ASK + " release"
TEST = SEND + " reply shortcut"
CHANGE = TEST + " redirect:cancel"
CHOOSE = CHANGE + " record:cancel"
HOLD = CHOOSE + " object redirect:count record:count"
SCENES = {
    "look": ("preview", "A look costs nothing",
             "Three packets are still available. The visitor can walk away. As the designer, you can explore on your own or ask for a faster preview.",
             [("invite", "Invite a scripted adviser"), ("alone", "Design without advice")]),
    "alone": ("preview cancel record:cancel", "A direction of your own",
              "You cancelled the preview and chose to explain cancellation before anyone confirms. You needed no suggestion or permission from an adviser.",
              [("alone-share", "Share your reasoning with Library B")]),
    "alone-share": ("preview cancel record:cancel share", "An idea can travel",
                    "Library B can read your reason and still make a different choice. Try the other path to see what happens when speed comes first.", []),
    "invite": (ASK, "Would you send this question?",
               "“Could preview be faster?” You can still change your mind. Only sending reveals the question to the simulated adviser.",
               [("sent", "Send the question"), ("private", "Interrupt before sending")]),
    "private": (ASK + " pause release", "The question stayed private",
                "A later attempt to send it was refused. Compare that with stopping just after the adviser sees it.",
                [("sent", "Replay from the invitation and send")]),
    "sent": (SEND, "The adviser saw your question",
             "You can still stop a reply. You cannot take back the question.",
             [("reply", "Read the suggestion"), ("stop", "Interrupt and try a late reply")]),
    "stop": (SEND + " pause late", "The late reply was refused",
             "The adviser saw the question, but its reply could no longer enter the conversation. What would it have suggested?",
             [("reply", "Replay from sending and accept the reply")]),
    "reply": (SEND + " reply", "One less step?",
              "The adviser suggests reserving a packet as soon as someone looks. Would that leave visitors free to browse?",
              [("test", "Test the shortcut on a copy")]),
    "test": (TEST, "The shortcut breaks a promise",
             "The test copy fell from three packets to two without confirmation. The failure belongs to the shortcut. Your library still has three. What should the design explain?",
             [("change", "Make cancellation clear"), ("count", "Show the stock count")]),
    "count": (TEST + " record:count", "Make availability visible",
              "You recorded a design choice. The visitor still has to confirm to reserve a packet.",
              [("confirm", "Confirm twice as the visitor")]),
    "confirm": (TEST + " record:count confirm confirm", "One reservation, even after two clicks",
                "Only the first confirmation changed stock. A design decision and a visitor’s consent are separate actions.", []),
    "change": (CHANGE, "A different question",
               "You redirected the work from speed to reversibility. A change of direction leaves the decision open.",
               [("choice", "Record the cancellation design")]),
    "choice": (CHOOSE, "Who else can challenge this?",
               "A volunteer has a concern about consent. Try raising it, changing direction and recording another decision.",
               [("hold", "Raise the objection and retry"), ("share", "Share the decision with Library B")]),
    "share": (CHOOSE + " share", "A reason without an order",
              "Library B can read the decision and its basis. It receives no authority to reserve seeds or decide for anyone else.", []),
    "hold": (HOLD, "The objection survived",
             "Changing the design did not settle the volunteer’s concern. Another person must review it before a decision can stand.",
             [("review", "Simulate a separate review"), ("dissent", "Share only the safe objection")]),
    "review": (HOLD + " review", "The choice is open again",
               "The fictional reviewer checked consent and repairs. The reviewer made no design choice. The decision still belongs to the human owner.", []),
    "dissent": (HOLD + " share", "Disagreement can travel too",
                "Library B sees a request for consent review. The disputed decision stays out of the exchange.", []),
    "start": ("", "Can I look without reserving?",
              "A seed library has three packets of blue flax. You’re designing its checkout. Protect a visitor’s freedom to browse, then decide how much help you want from an adviser.",
              [("look", "Preview one packet")]),
}


def replay(path):
    library = Library()
    for step in path.split():
        action, _, direction = step.partition(":")
        library.act(action, direction or "count")
    return library.state()


def scene(name):
    path, title, explanation, choices = SCENES[name]
    state = replay(path)
    order = "Reserved" if state["confirmed"] else "Preview only" if state["pending"] else "None"
    links = "".join(f'<a href="#{target}">{label} →</a>' for target, label in choices)
    if name != "start":
        links += '<a class="restart" href="#start">Start again</a>'
    rows = "".join(f"<li>{escape(line)}</li>" for line in state["log"])
    record = f"<details><summary>See the Bicycle run</summary><ol>{rows}</ol></details>" if rows else ""
    return f"""<article id="{name}" tabindex="-1" aria-labelledby="{name}-title">
<h2 id="{name}-title">{title}</h2>
<p>{explanation}</p>
<dl><div><dt>In stock</dt><dd>{state['stock']} packets</dd></div>
<div><dt>Your request</dt><dd>{order}</dd></div>
<div><dt>Design choice</dt><dd>{state['choice'].capitalize()}</dd></div></dl>
<nav aria-label="Choose your next step">{links}</nav>{record}
</article>"""


def render():
    source = (HERE / "demo/index.html").read_text(encoding="utf-8")
    packet = source[source.index('<svg aria-hidden="true" class="packet"'):].split("</svg>", 1)[0] + "</svg>"
    css = (HERE / "tour.css").read_text(encoding="utf-8")
    scenes = "\n".join(map(scene, SCENES))
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Bicycle · The seed library | Open Design Governance Initiative</title>
<style>{css}</style></head>
<body>
<header><b>ODGI</b> Open Design Governance Initiative</header>
<main>
<div class="cover"><h1>Bicycle</h1><p>Seed library · Guided replay</p>{packet}</div>
<div class="story">{scenes}</div>
</main>
<footer>
<p>Bicycle illustrates ODGI’s two purposes. It checks what changes for the visitor and gives the designer room to choose, question or decline advice. This guided replay uses fictional, recorded runs. The Python reference implementation lets you try actions in your own order.</p>
<nav aria-label="Release resources">
<a href="protocol/ODGI-CORE-v0.4.md">Core v0.4 specification</a>
<a href="QUICKSTART.md">Reproduction instructions</a>
<a href="MANIFESTO.md">Founder’s manifesto</a>
<a href="https://github.com/eres/odgi/tree/v0.4.0">Browse the source</a>
</nav>
</footer>
</body></html>
"""


if __name__ == "__main__":
    sys.stdout.buffer.write(render().encode())
