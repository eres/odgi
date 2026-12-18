"""Black-box Core 0.4 runner. Only the child process knows the implementation."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "protocol" if (HERE / "protocol").exists() else HERE.parent / "architecture"
PINS = {
    "odgi-0.4.vectors.json": "6c6d7986423f538b605284815d97f7b1143b75f7493a3426c645e93c4ffdcc52",
    "odgi-0.4.schema.json": "6c6f1dff33963c1dfb5e14e95156857d634983c2345272dedf29b5090b6b38c1",
    "odgi-0.4.fixtures.schema.json": "b60b28e0bc6c435b8ad800fdf47df17a5f85dbd65c0007a97bcec6af1aecf179",
}


def oracle():
    for name, digest in PINS.items():
        data = (PROTOCOL / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Unreviewed input: " + name)
        if name.endswith("vectors.json"):
            vectors = json.loads(data)
    return vectors


def wire(step, content):
    if "rawHex" in step:
        return step["rawHex"]
    raw = step["raw"] if "raw" in step else json.dumps(content, ensure_ascii=False)
    return raw.encode("utf-8").hex()


def command_trace(v, trace):
    yield (dict(action="init", scope=trace["scope"], revision=trace.get("revision", 0),
                callers=v["callers"], inaccessibleCallers=v["inaccessibleCallers"]),
           {"status": "ready"})
    for s in trace["steps"]:
        action, e = s["action"], s["expect"].copy()
        request = {"action": action}
        if action == "restart":
            request["recoverable"] = s["recoverable"]
        if action == "command":
            facts = v["commandDefaults"] | s.get("facts", {})
            content = None
            if "payload" in s:
                envelope = dict(v=v["version"], scope=trace["scope"], key=s["key"])
                content = dict(envelope, type="command", at=s["at"], body=v["bodies"][s["payload"]])
                result = dict(envelope, type="result")
                for field in ("code", "effect", "rev"):
                    result[field] = e.pop(field)
                obs = {key: e.pop(key) for key in ("counts", "visible", "erased") if key in e}
                e = dict(obs, result=result, state=e)
            request.update(wireHex=wire(s, content), caller=s["caller"],
                           now=facts.pop("now"), delivery=facts.pop("delivery"), facts=facts)
        yield request, e


def exchange_trace(v, trace):
    for s in trace["steps"]:
        action, e = s["action"], s["expect"].copy()
        if "display" in e:
            e["display"] = v["snapshots"][e["display"]]
        if "payload" in s:
            snapshot = v["snapshots"][s["payload"]]
        else:
            # Only select a fictional destination. Forward the original bytes.
            try:
                raw = json.loads(s["raw"])
                snapshot = raw if isinstance(raw, dict) else {}
            except ValueError:
                snapshot = {}
        request = dict(action=action, facts=v["exchangeDefaults"] | s.get("facts", {}),
                       recipient=snapshot.get("audience"), purpose=snapshot.get("purpose"))
        if action == "read":
            request["lookup"] = {k: snapshot[k] for k in ("source", "scope", "id")}
        else:
            request["wireHex"] = wire(s, snapshot)
        yield request, e


def cases(v):
    for t in v["commandTraces"]:
        yield t["id"], list(command_trace(v, t))
    for t in v["exchangeTraces"]:
        yield t["id"], list(exchange_trace(v, t))
    for q in v["qualityCases"]:
        request = {k: q[k] for k in ("packet", "start", "steps")}
        yield q["id"], [(dict(request, action="quality"), {"finding": q["finding"]})]


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate response member")
    return obj


def response_integer(token):
    if token == "-0":
        raise ValueError("negative zero")
    return int(token)


def encode(value):
    # Structural equality including distinct boolean and integer types.
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def check(command, steps, verbose):
    inputs = "".join(encode(request) + "\n" for request, _ in steps)
    child = subprocess.run(command, input=inputs.encode(), capture_output=True, timeout=10)
    if child.returncode:
        raise ValueError(f"adapter exited {child.returncode}: {child.stderr.decode(errors='replace')[:500]}")
    lines = child.stdout.decode("utf-8").split("\n")
    if lines[-1] == "":
        lines.pop()
    if len(lines) != len(steps):
        raise ValueError(f"expected {len(steps)} lines, received {len(lines)}")
    errors = []
    offset = int(steps[0][0]["action"] == "init")
    for number, ((request, expected), line) in enumerate(zip(steps, lines), 1-offset):
        try:
            actual = json.loads(line, object_pairs_hook=unique, parse_int=response_integer)
            if verbose:
                print(f"  {number} {request['action']} {encode(actual)}")
            if encode(expected) != encode(actual):
                errors.append(f"step {number} expected {encode(expected)} got {encode(actual)}")
        except ValueError as exc:
            errors.append(f"step {number} malformed response: {exc}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", help="run one named trace or quality case")
    parser.add_argument("--verbose", action="store_true", help="show each actual response")
    parser.add_argument("--adapter", nargs=argparse.REMAINDER, help="alternate executable and arguments")
    args = parser.parse_args()
    command = args.adapter or [sys.executable, "-B", str(HERE / "cli.py"), "driver"]
    total = failed = checks = 0
    for name, steps in cases(oracle()):
        if args.trace and args.trace != name:
            continue
        total += 1
        count = len(steps) - int(steps[0][0]["action"] == "init")
        checks += count
        try:
            errors = check(command, steps, args.verbose)
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            errors = [str(exc)]
        if errors:
            failed += 1
        print(f"{'FAIL' if errors else 'PASS'} 0.4 {name} ({count})")
        for message in errors:
            print(" ", message)
    if not total:
        parser.error("no matching case")
    print(f"Core 0.4 | {total-failed}/{total} cases passed | {checks} checks | {failed} failed cases")
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
