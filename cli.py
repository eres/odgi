"""Local test adapters. Driver requests belong on a trusted pipe only."""
import argparse
import json
import sys

from host import Host
from producer import Producer
from quality import finding
from reader import Reader


class Driver:
    def __init__(self):
        self.host = None
        self.producer = Producer()
        self.readers = {}

    def step(self, request):
        action = request["action"]
        if action == "init" and not self.host:
            self.host = Host(request["scope"], request["callers"], request["inaccessibleCallers"],
                             request["revision"])
            return {"status": "ready"}
        if action == "quality":
            return {"finding": finding(request["packet"], request["start"], request["steps"])}
        if action in ("import", "export", "read"):
            recipient = request.get("recipient")
            before = self.host.inspect() if self.host else None
            if action == "export":
                response = self.producer.export(bytes.fromhex(request["wireHex"]), recipient,
                                                request.get("purpose"), request.get("facts", {}))
            else:
                reader = self.readers.setdefault(recipient, Reader(recipient))
                response = reader.handle(request)
            after = self.host.inspect() if self.host else None
            return dict(response, operationalEffects=int(before != after))
        if action == "command":
            before = self.host.inspect()
            response = self.host.observe(bytes.fromhex(request["wireHex"]), request.get("caller"),
                                         request.get("now"), request.get("facts", {}), request.get("delivery"))
            if "status" in response and self.host.inspect() != before:
                raise RuntimeError("transport refusal changed state")
            return response
        if action == "restart":
            return dict(recovered=self.host.restart(request["recoverable"]), counts=self.host.sinks.counts)
        if action == "open":
            return dict(status=self.host.open_replacement("replacement", True), counts=self.host.sinks.counts)
        if action == "pass":
            return dict(counts=self.host.sinks.counts)
        raise ValueError("unknown driver action")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["driver", "play", "transcript", "exchange", "command"])
    parser.add_argument("--scope", default="seed.choice", help="fictional scope for one raw command")
    parser.add_argument("--caller", default="maker", help="fictional principal for one raw command")
    args = parser.parse_args()
    if args.mode == "command":
        from seed import CHECKS, ROLES
        host = Host(args.scope, ROLES)
        print(json.dumps(host.command(sys.stdin.buffer.read(), args.caller, 10, CHECKS, "released")))
        return
    if args.mode == "driver":
        driver = Driver()
        for line in sys.stdin:
            print(json.dumps(driver.step(json.loads(line))), flush=True)
    else:
        from seed import run
        run(args.mode)


if __name__ == "__main__":
    main()
