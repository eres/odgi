"""Recipient-local historical reader. No command host, exporter or roles."""
from copy import deepcopy
import json
import sys

from wire import parse


class Reader:
    def __init__(self, recipient):
        self.recipient = recipient
        self.lines = {}

    @staticmethod
    def permitted(facts):
        return (facts.get("withdrawn") is False
                and all(facts.get(k) is True for k in (
                    "sourceBound", "audience", "purpose", "permission",
                    "derivativesCleared", "localStanding", "safeStanding")))

    def receive(self, data, purpose, facts):
        error, item = parse(data, "snapshot")
        if error:
            return {"status": error}
        if item["audience"] != self.recipient or item["purpose"] != purpose or not self.permitted(facts):
            return {"status": "withheld"}
        key = item["source"], item["scope"]
        line = self.lines.get(key)
        parent, name = item["parent"], item["id"]
        if line is None:
            if parent is not None:
                return {"status": "quarantined"}
            line = self.lines[key] = {"purpose": purpose, "items": {}, "tip": None, "blocked": False}
        if line["purpose"] != purpose:
            return {"status": "withheld"}
        if line["blocked"]:
            return {"status": "quarantined"}
        items = line["items"]
        if name in items:
            if items[name] == item:
                return {"status": "duplicate"}
            line["blocked"] = True
            return {"status": "quarantined"}
        if parent is not None and parent not in items:
            return {"status": "quarantined"}
        if parent != line["tip"]:
            line["blocked"] = True
            return {"status": "quarantined"}
        items[name] = item
        line["tip"] = name
        return {"status": "historical", "display": deepcopy(item)}

    def read(self, lookup, purpose, facts):
        if not self.permitted(facts):
            return {"status": "withheld"}
        line = self.lines.get((lookup["source"], lookup["scope"]))
        if line and not line["blocked"] and line["purpose"] == purpose:
            item = line["items"].get(lookup["id"])
            if item:
                return {"status": "historical", "display": deepcopy(item)}
        return {"status": "withheld"}

    def handle(self, request):
        facts, purpose = request.get("facts", {}), request.get("purpose")
        if request["action"] == "read":
            return self.read(request["lookup"], purpose, facts)
        if request["action"] == "import":
            return self.receive(bytes.fromhex(request["wireHex"]), purpose, facts)
        return {"status": "invalid"}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 reader.py RECIPIENT < requests.jsonl")
    reader = Reader(sys.argv[1])
    for line in sys.stdin:
        print(json.dumps(reader.handle(json.loads(line))), flush=True)
