"""Privileged offline fixture adapter for the independent exchange subset."""
import json
import sys
from odgi.exchange import exchange


def main():
    outgoing, incoming = {}, {}
    for line in sys.stdin:
        r = json.loads(line)
        op, who = r["action"], r.get("recipient")
        data = r["lookup"] if op == "read" else bytes.fromhex(r["wireHex"])
        store = outgoing if op == "export" else incoming.setdefault(who, {})
        status, display = exchange(store, op, data, who, r.get("purpose"), r.get("facts"))
        result = dict(status=status, operationalEffects=0)  # no operational host
        if display:
            result["display"] = display
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
