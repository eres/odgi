"""Independent Core 0.4 snapshot subset. No command dispatcher or fixture dependencies."""
import copy
import re


class Parser:
    """Recursive descent on decoded UTF-8. Check original tokens before version."""

    def __init__(self, data):
        self.s = data.decode("utf-8")
        self.i = 0

    def take(self, token):
        while self.i < len(self.s) and self.s[self.i] in " \t\r\n":
            self.i += 1
        if self.s.startswith(token, self.i):
            self.i += len(token)
            return True
        return False

    def unit(self):
        digits = self.s[self.i:self.i+4]
        if not re.fullmatch("[0-9a-fA-F]{4}", digits):
            raise ValueError
        self.i += 4
        return int(digits, 16)

    def string(self):
        if not self.take('"'):
            raise ValueError
        out = []
        while True:
            c = self.s[self.i]
            self.i += 1
            if c == '"':
                return "".join(out)
            if ord(c) < 32:
                raise ValueError
            if c == "\\":
                esc = self.s[self.i]
                self.i += 1
                if esc == "u":
                    n = self.unit()
                    if 0xd800 <= n <= 0xdbff and self.s.startswith("\\u", self.i):
                        self.i += 2
                        low = self.unit()
                        if not 0xdc00 <= low <= 0xdfff:
                            raise ValueError
                        n = 65536 + (n - 0xd800) * 1024 + low - 0xdc00
                    if 0xd800 <= n <= 0xdfff:
                        raise ValueError
                    c = chr(n)
                else:
                    c = dict(zip('"\\/bfnrt', '"\\/\b\f\n\r\t'))[esc]
            out.append(c)

    def value(self):
        if self.take("{"):
            obj = {}
            if not self.take("}"):
                while True:
                    key = self.string()
                    if key in obj or not self.take(":"):
                        raise ValueError
                    obj[key] = self.value()
                    if self.take("}"):
                        break
                    if not self.take(","):
                        raise ValueError
            return obj
        if self.take("["):
            items = []
            if not self.take("]"):
                while True:
                    items.append(self.value())
                    if self.take("]"):
                        break
                    if not self.take(","):
                        raise ValueError
            return items
        for name, value in (("null", None), ("true", True), ("false", False)):
            if self.take(name):
                return value
        if self.s[self.i] == '"':
            return self.string()
        match = re.compile("0|[1-9][0-9]{0,15}").match(self.s, self.i)
        if not match or int(match[0]) > 9007199254740991:
            raise ValueError
        self.i = match.end()
        return int(match[0])


def identifier(s):
    return isinstance(s, str) and bool(re.fullmatch("[a-z0-9][a-z0-9._-]{0,79}", s))


def prose(s):
    return isinstance(s, str) and 1 <= len(s) <= 512


def valid_entry(e):
    if not isinstance(e, dict) or e.keys() - {"kind", "origin", "text", "basis", "evidence"}:
        return False
    kind = e.get("kind")
    if (kind not in ("intuition", "interpretation", "recommendation", "observation", "decision", "dissent")
            or e.get("origin") not in ("human", "agent", "mixed", "undisclosed")
            or not prose(e.get("text"))):
        return False
    if ("basis" in e or kind == "decision") and not prose(e.get("basis")):
        return False
    if kind != "observation":
        return "evidence" not in e
    ev = e.get("evidence")
    return (isinstance(ev, dict) and ev.keys() == {"source", "method", "window", "appliesTo", "limitation"}
            and all(map(prose, ev.values())))


def valid(s):
    ids = {"source", "scope", "id", "audience"}
    if (s.keys() != ids | {"v", "type", "standing", "view", "purpose", "parent"}
            or s["type"] != "snapshot" or not all(identifier(s[k]) for k in ids)
            or not prose(s["purpose"]) or (s["parent"] is not None and not identifier(s["parent"]))):
        return False
    view = s["view"]
    if not isinstance(view, dict) or view.keys() != {"entries", "limit"} or view["limit"] != "partial":
        return False
    entries = view["entries"]
    if not isinstance(entries, list) or len(entries) > 32 or not all(map(valid_entry, entries)):
        return False
    kinds = {e["kind"] for e in entries}
    return (s["standing"] == "open" or (s["standing"] == "decided" and "decision" in kinds)
            or (s["standing"] == "contested" and "dissent" in kinds))


def decode(data):
    try:
        p = Parser(data)
        s = p.value()
        p.take("")
        if p.i == len(p.s) and isinstance(s, dict) and isinstance(s.get("v"), str):
            if s["v"] != "0.4":
                return "unsupported", None
            if valid(s):
                return "ok", s
    except (KeyError, IndexError, ValueError, RecursionError):
        pass
    return "invalid", None


def exchange(store, action, data, recipient, purpose, facts):
    """One receiver's private state OR one producer's allocation, never shared."""
    denied = ("withheld", None)
    writing = action == "export"
    if action != "read":
        status, s = decode(data)
        if status != "ok":
            return status, None
    else:
        s = data
    required = ["sourceBound", "audience", "purpose", "permission", "derivativesCleared", "localStanding", "safeStanding"]
    if (not isinstance(facts, dict) or facts.get("withdrawn") is not False
            or any(facts.get(k) is not True for k in required)):
        return denied
    key = s["source"] + "/" + s["scope"]
    line = store.get(key, {"audience": recipient, "purpose": purpose, "items": {}, "blocked": False})
    if (line["audience"], line["purpose"]) != (recipient, purpose):
        return denied
    items = line["items"]
    old = items.get(s["id"])
    if action == "read":
        return ("historical", copy.deepcopy(old)) if old and not line["blocked"] else denied
    if action not in ("export", "import") or (s["audience"], s["purpose"]) != (recipient, purpose):
        return denied

    rejected = denied if writing else ("quarantined", None)
    if line["blocked"]:
        return rejected
    if old == s:
        return ("exported", s) if writing else ("duplicate", None)
    if not old and s["parent"] is not None and s["parent"] not in items:
        return rejected
    if old or any(row["parent"] == s["parent"] for row in items.values()):
        if not writing:
            line["blocked"] = True
        return rejected
    items[s["id"]] = copy.deepcopy(s)
    store[key] = line
    return ("exported" if writing else "historical"), s
