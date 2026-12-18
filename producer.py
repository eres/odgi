"""Trusted, fictional disclosure checks and allocation local to one producer."""
from copy import deepcopy

from wire import parse


class Producer:
    def __init__(self):
        self.history = {}

    def export(self, data, recipient, purpose, facts):
        error, candidate = parse(data, "snapshot")
        if error:
            return {"status": error}
        refused = {"status": "withheld"}
        checks = ("sourceBound", "audience", "purpose", "permission",
                  "derivativesCleared", "localStanding", "safeStanding")
        if facts.get("withdrawn") is not False or not all(facts.get(k) is True for k in checks):
            return refused
        allocation = recipient, purpose
        if (candidate["audience"], candidate["purpose"]) != allocation:
            return refused
        key = candidate["source"], candidate["scope"]
        issued = self.history.get(key, {})
        name = candidate["id"]
        if name in issued:
            if candidate != issued[name]:
                return refused
        else:
            tip = next(reversed(issued), None)
            if candidate["parent"] != tip:
                return refused
            if tip and (issued[tip]["audience"], issued[tip]["purpose"]) != allocation:
                return refused
            issued[name] = candidate
            self.history[key] = issued
        return {"status": "exported", "display": deepcopy(candidate)}
