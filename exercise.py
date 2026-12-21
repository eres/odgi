"""Fictional first use. Run from a trusted distribution with Python and Git."""
from collections import Counter
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
REASON = "Neighbours need no account"
OBJECT = "Private portraits lack permission"
REPAIR = "Independent review verified removal, consent and mandate"
REVISED = "Browse titles without exposing portraits"
FINAL = "Publish titles only"
NOTES = "Check access. Keep every reason. Stop for objections. Seek independent review."
CHECKS = [(None, 5), (b"sign-in", 4), (b"public ", 4), (b"public\n", 0)]


def expect(value, wanted):
    if value != wanted:
        raise RuntimeError(f"Expected {wanted!r}, observed {value!r}")


def observer(data):
    return 5 if data is None else 0 if data in (b"public", b"public\n") else 4


def run(base):
    app = base / "odgi"
    env = dict(HOME=str(base), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               PATH=os.pathsep.join([str(Path(sys.executable).parent), str(Path(shutil.which("git")).parent),
                                     os.defpath]))
    counts = Counter()
    cwd = base

    def command(*args, data=None, code=0):
        proc = subprocess.run(args, cwd=cwd, env=env, input=data, capture_output=True, timeout=20)
        if proc.returncode != code:
            raise RuntimeError((args, proc.returncode, proc.stderr))
        return proc.stdout

    def git(*args):
        counts["git"] += 1
        return command("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args)

    def cli(*args, **kw):
        counts["cli"] += 1
        return command(app, *args, **kw)

    def result(*args, **kw):
        return json.loads(cli("--json", *args, **kw))

    def revision():
        return result("decision", "show", "door")["revision"]

    def decide(code=0):
        cli("decision", "commit", "door", "--at", revision(), "--confirm", code=code)

    print(platform.system(), platform.machine(), platform.python_version(), git("--version").decode().strip())
    archive, dist = base / "source.zip", base / "extracted"
    print(command(sys.executable, "-B", ROOT / "package.py", archive).decode().strip())
    with ZipFile(archive) as z:
        z.extractall(dist)
    command(sys.executable, "-B", dist / "package.py")
    command(sys.executable, "-B", dist / "install.py", app)
    plan = json.loads((dist / "examples/archive.json").read_bytes())
    offline = base / "moved"
    dist.rename(offline)
    cli("--version")
    for existing in (False, True):
        cwd = base / ("Old harbour" if existing else "New harbour")
        cwd.mkdir()
        counts.clear()
        principle = "原則/Access rules.md" if existing else "Principle.md"

        def snapshot():
            return (git("rev-parse", "HEAD"), git("ls-files", "-s"),
                    (cwd / principle).read_bytes(), (cwd / "unrelated").read_bytes())

        if existing:
            git("init", "-q")
            path = cwd / principle
            path.parent.mkdir()
            path.write_text("Open doors")
            git("add", principle)
            git("commit", "-qm", "Initial")
            path.write_text("Anonymous access")
            git("add", principle)
            path.write_text("Anonymous access, even at night")
            (cwd / "unrelated").write_text("Keep")
            before = snapshot()
            plan = dict(plan, documents={principle: None, "Circle.md": NOTES})
        setup = ("init", "--config", "-")
        data = json.dumps(plan).encode()
        cli(*setup, "--dry-run", data=data)
        expect((cwd / ".odgi").exists(), False)
        cli(*setup, "--yes", data=data)
        cli("decision", "add", "door", principle, "Open everything", REASON)
        for sample, code in CHECKS:
            if sample is not None:
                (cwd / "access").write_bytes(sample)
            expect(observer(sample), code)
            cli("check", code=code)
            if code:
                decide(3)
        cli("evidence", "add", "door", "access")
        cli("adviser", "configure", "fiction")
        question = "Who cannot browse?"
        auth = result("advise", "prepare", "door", question)["authorize"]
        answer = result("advise", "send", "door", question, "--authorize", auth, "--non-retaining")
        expect("Fictional" in answer["untrusted_advice"], True)
        cli("advise", "cancel")
        cli("adviser", "configure", "off")
        cli("decision", "challenge", "door", OBJECT)
        stale = revision()
        cli("decision", "revise", "door", FINAL, REVISED)
        cli(*setup, "--yes", data=data)
        expect(result("status")["decisions"]["door"], dict(holds=1, standing="open"))
        decide(3)
        held = base / (cwd.name + "-held.md")
        held.write_bytes(cli("history", "--markdown"))
        resolve = ("decision", "resolve", "door", REPAIR, "--reviewed", "--at")
        cli(*resolve, stale, code=3)
        cli(*resolve, revision())
        expect(result("status")["decisions"]["door"], dict(holds=0, standing="open"))
        decide()
        export = ("export", "door", "museum", "study")
        auth = result(*export)["authorize"]
        expect(cli(*export, "--authorize", "denied", code=3), b"")
        wire = cli(*export, "--authorize", auth)
        expect(json.loads(wire)["view"]["entries"],
               [dict(kind="decision", text=FINAL, basis=REVISED, origin="human")])
        for private in (OBJECT, REASON, "access file", REPAIR, question):
            expect(private.encode() in wire, False)
        (base / (cwd.name + ".md")).write_bytes(cli("history", "--markdown"))
        if existing:
            expect(snapshot(), before)
        # Also verify the handoff in the separate reference implementation.
        facts = dict(sourceBound=True, audience=True, purpose=True, permission=True,
                     derivativesCleared=True, localStanding=True, safeStanding=True, withdrawn=False)
        request = dict(action="import", wireHex=wire.hex(), facts=facts, purpose="study")
        ref = command(sys.executable, "-B", offline / "reader.py", "museum", data=json.dumps(request).encode())
        expect(json.loads(ref), dict(status="historical", display=json.loads(wire)))
        cwd = base / (cwd.name + "-reader")
        cwd.mkdir()
        cli("create", "museum")
        (cwd / "record.json").write_bytes(wire)
        (cwd / "Local.md").write_text("Decide locally.")
        cli("decision", "add", "door", "Local.md", "Keep local", "Different collection")
        cli("decision", "challenge", "door", "Local concern")
        previous = cli("status")
        prior_events = result("history")
        for op in ("import", "read"):
            args = (op, "record.json", "canal", "study", "--authorize")
            expect(cli(*args, "denied", code=3), b"")
            expect(result(*args, auth)["display"], json.loads(wire))
        expect(cli("status"), previous)
        expect(result("history"), prior_events)
        decide(3)
        print("mapped" if existing else "empty", dict(counts), "checks 5/4/4/0, hold survived, handoff exact")

    app.unlink()
    for project in ("Old harbour", "New harbour"):
        expect(OBJECT in (base / (project + "-held.md")).read_text(), True)
        journal = (base / (project + ".md")).read_text()
        for text in (REASON, OBJECT, REPAIR, REVISED, FINAL, "commit"):
            expect(text in journal, True)
    print("Both journals readable after removing executable")

    cwd = base / "Notes"
    cwd.mkdir()
    counts.clear()
    git("init", "-q")
    (cwd / "AGENTS.md").write_text(NOTES)
    (cwd / "Principle.md").write_bytes((base / "New harbour/Principle.md").read_bytes())
    log = cwd / "Decision.md"
    log.write_text(f"# Open everything\n\n{REASON}\n")
    git("add", "AGENTS.md", "Principle.md", "Decision.md")
    git("commit", "-qm", "Propose")
    for sample, code in CHECKS:
        access = cwd / "access"
        if sample is not None:
            access.write_bytes(sample)
        expect(observer(access.read_bytes() if access.exists() else None), code)
    log.write_text(log.read_text() + f"\nEvidence in access. Reject sign-in.\n\n## Hold\n\n{OBJECT}\n")
    git("add", "Decision.md", "access")
    git("commit", "-qm", "Pause")
    saved = git("show", "HEAD:Decision.md")
    expect(OBJECT.encode() in saved, True)
    log.write_text("Interrupted edit")
    log.write_bytes(git("show", "HEAD:Decision.md"))
    expect(log.read_bytes(), saved)
    log.write_text(log.read_text() + f"\n## Review\n\n{REPAIR}\n\n## Decided\n\n{FINAL}\n\n{REVISED}\n")
    git("add", "Decision.md")
    git("commit", "-qm", "Repair")
    recorded = git("show", "HEAD:Decision.md").decode()
    for text in (REASON, OBJECT, REPAIR, REVISED, FINAL):
        expect(text in recorded, True)
    excerpt = recorded.split("## Decided\n\n")[1]
    expect(excerpt, FINAL + "\n\n" + REVISED + "\n")
    receiver = base / "Notes-reader"
    receiver.mkdir()
    mandate = receiver / "Local practice.md"
    mandate.write_text("Only the local circle decides. Choice open.")
    before = mandate.read_bytes()
    (receiver / "Cleared excerpt.md").write_text(excerpt)
    received = (receiver / "Cleared excerpt.md").read_text()
    expect(received, FINAL + "\n\n" + REVISED + "\n")
    for private in (OBJECT, REASON, REPAIR):
        expect(private in received, False)
    expect(mandate.read_bytes(), before)
    print("notes", dict(counts), "checks 5/4/4/0, hold and reasons recovered, manual excerpt exact")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        run(Path(tmp).resolve())
