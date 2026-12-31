"""Local DGF agent tools v1. No discovery, network, source reads or approvals."""
import json
from pathlib import Path
import sqlite3
import sys
import time
import uuid

from .advice import invalid_number, unique
from .dgf import LAYERS, valid_text
from .memory import Memory
from .store import Refusal, atomic, digest, encode, owned, require

MODERN = '2026-07-28'
META = 'io.modelcontextprotocol/'
INFO = dict(name='odgi', version='1.0.0')
PROTOCOLS = ("2025-11-25", "2025-06-18")
MAX_INPUT = 131072
ERRORS = (Refusal, OSError, ValueError, TypeError, KeyError, RecursionError, sqlite3.Error)
LAYERS_BY_TOOL = {
    "criteria": ("principles", "guidelines"),
    "patterns": ("patterns",),
    "components": ("system",),
    "contracts": ("contracts",),
}
WRITES = {
    "propose_change": "proposal",
    "observe": "observed",
    "propose_evaluation": "proposal",
    "prepare_review": "proposal",
    "propose_learning": LAYERS["learning"],
}
STR = dict(type="string", minLength=1, maxLength=8192)


def schema(required="", optional=""):
    fields = {name: STR for name in (required + " " + optional).split()}
    if "query" in fields:
        fields["query"] = dict(STR, maxLength=1024, description="Literal search, up to 64 terms.")
    if "references" in fields:
        fields["references"] = dict(type="array", items=schema("id revision"), minItems=1, maxItems=12)
    return dict(type="object", properties=fields, required=required.split(), additionalProperties=False)


def validate(value, spec):
    if spec["type"] == "object":
        require(isinstance(value, dict) and set(spec["required"]) <= value.keys() <= spec["properties"].keys(),
                "Check argument names.")
        for name, child in value.items():
            validate(child, spec["properties"][name])
    elif spec["type"] == "array":
        require(isinstance(value, list) and spec["minItems"] <= len(value) <= spec["maxItems"], "Check references.")
        for child in value:
            validate(child, spec["items"])
    else:
        require(valid_text(value) and len(value) <= spec["maxLength"], "Provide short printable text.")


def tools(permissions):
    specs = {}

    def add(name, description, required="", optional="product"):
        specs[name] = dict(name=name, description=description, inputSchema=schema(required, optional),
                           annotations=dict(readOnlyHint=name not in WRITES))

    add("products", "List explicitly allowed product labels.", optional="")
    add("context", "Show active product and permissions.", optional="")
    add("sessions", "Read recent untrusted pending drafts or one by session id.", optional="product id")
    add("search", "Search the indexed snapshot by text or exact filters.", optional="product query id layer scope status source revision")
    add("decision", "Read a decision by its indexed decision: ID.", "id")
    add("evidence", "Read a current record with its evidence references. No file access.",
        "id", "product revision")
    add("conflicts", "Find declared conflicts and open objections.")
    for name, layers in LAYERS_BY_TOOL.items():
        add(name, "Find candidates in " + ", ".join(layers) + ". Verify scope, status and authority.",
            optional="product query")
    for name, fields in WRITES.items():
        if ("observe" if name == "observe" else "propose") in permissions:
            add(name, "Save a private draft for human review. Include current indexed references.",
                "question rationale references " + fields)
    return specs


def decode(data):
    require(len(data) <= MAX_INPUT, "Request too large.")
    return json.loads(data.decode("utf8"), object_pairs_hook=unique, parse_constant=invalid_number)


class Service:
    def __init__(self, path):
        self.path = Path(path)
        self.config = self.load()
        self.products = self.config["products"]
        self.active = self.config["active"]
        self.permissions = self.config.get("permissions", ["read"])
        require(self.config.keys() <= {"products", "active", "permissions"}
                and isinstance(self.permissions, list) and "read" in self.permissions
                and set(self.permissions) <= {"read", "propose", "observe"}
                and isinstance(self.products, dict) and self.active in self.products
                and all(valid_text(k) and Path(v).is_absolute() for k, v in self.products.items()),
                "Check configuration.")
        self.tools = tools(self.permissions)

    def load(self):
        require(self.path.is_absolute() and self.path.resolve() == self.path, "Use absolute ordinary paths.")
        owned(self.path.parent, directory=True)
        owned(self.path)
        return decode(self.path.read_bytes())

    def call(self, name, args):
        require(self.load() == self.config, "Restart after changing access.")
        require(name in self.tools, "Unavailable tool.")
        validate(args, self.tools[name]["inputSchema"])
        product = args.get("product", self.active)
        require(product in self.products, "Product unavailable.")
        metadata = {}
        if name == "products":
            result = sorted(self.products)
        elif name == "context":
            result = dict(active=self.active, permissions=self.permissions)
        else:
            path = Path(self.products[product])
            require(path.resolve() == path, "Use an ordinary index.")
            owned(path.parent, directory=True)
            owned(path)
            folder = self.path.parent / ("sessions-" + digest(encode([self.path.name, product, str(path)])))
            if name == "sessions":
                result = sessions(folder, args.get("id"), product)
            else:
                with Memory(path, readonly=True) as memory:
                    # Pin one SQLite snapshot across criteria and multi-reference drafts.
                    memory.db.execute("BEGIN")
                    result = self.read_snapshot(memory, product, name, args, folder, metadata)
        return dict(version=1, product=product, result=result, **metadata)

    def read_snapshot(self, memory, product, name, args, folder, metadata):
        return run(memory, product, name, args, folder, metadata)


def sessions(folder, key, product):
    if not folder.exists():
        return []
    owned(folder, directory=True)
    entries = sorted(folder.glob("*.json"), reverse=True)
    if key:
        entries = [p for p in entries if p.stem == key]
    records = []
    for path in entries[:20]:
        owned(path)
        draft = json.loads(path.read_bytes())
        require(draft["id"] == path.stem and draft["product"] == product and draft["status"] == "pending",
                "Check session custody.")
        records.append(draft)
    return records


def run(memory, product, name, args, folder, metadata):
    def search(**filters):
        rows = memory.search(product, limit=51, max_bytes=2097152, **filters)
        if len(rows) > 50:
            metadata["truncated"] = True
        return rows[:50]

    if name in WRITES:
        layers = []
        for ref in args["references"]:
            rows = search(id=ref["id"])
            require(len(rows) == 1 and rows[0]["revision"] == ref["revision"], "Refresh references.")
            layers.append(rows[0]["layer"])
        require(name != "propose_learning" or "memory" in layers, "Learning requires a memory case.")
        folder.mkdir(mode=0o700, exist_ok=True)
        owned(folder, directory=True)
        key = f"{time.time_ns()}-{uuid.uuid4().hex}"
        draft = dict(version=1, id=key, tool=name, product=product, status="pending", author="agent", fields=args)
        atomic(folder / (key + ".json"), encode(draft))
        return draft
    if name in LAYERS_BY_TOOL:
        return [row for layer in LAYERS_BY_TOOL[name]
                for row in search(query=args.get("query", ""), layer=layer)]
    if name == "conflicts":
        return dict(conflicts=search(conflicts=True), objections=search(objections=True))
    if name == "decision":
        require(args["id"].startswith("decision:"), "Use a decision ID.")
    return search(**{k: v for k, v in args.items() if k != "product"})


class Stdio:
    def __init__(self, service):
        self.service = service
        self.phase = "new"

    def respond(self, line):
        identifier = None

        def error(code, message):
            return dict(jsonrpc="2.0", id=identifier, error=dict(code=code, message=message))

        try:
            msg = decode(line)
        except ERRORS:
            return error(-32700, "Parse error")
        if (not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str)
                or ("id" in msg and type(msg["id"]) not in (str, int))):
            return error(-32600, "Invalid request")
        method, params = msg["method"], msg.get("params", {})
        if "id" not in msg:
            if method == "notifications/initialized" and self.phase == "starting" and isinstance(params, dict):
                self.phase = "ready"
            return
        identifier = msg["id"]
        if not isinstance(params, dict):
            return error(-32602, "Invalid params")
        meta = params.get("_meta", {})
        if not isinstance(meta, dict):
            return error(-32602, "Invalid metadata")
        modern = META + "protocolVersion" in meta or META + "clientCapabilities" in meta or method == "server/discover"
        if modern:
            version = meta.get(META + "protocolVersion")
            if not isinstance(version, str) or not isinstance(meta.get(META + "clientCapabilities"), dict):
                return error(-32602, "Missing request metadata")
            if version != MODERN:
                reply = error(-32022, "Unsupported protocol version")
                reply["error"]["data"] = dict(supported=[MODERN], requested=version)
                return reply
        if method == "server/discover":
            result = dict(supportedVersions=[MODERN], capabilities=dict(tools={}))
        elif method == "ping":
            result = {}
        elif method == "initialize" and not modern and self.phase == "new":
            requested = params.get("protocolVersion")
            if not isinstance(requested, str):
                return error(-32602, "Missing protocol version")
            self.phase = "starting"
            result = dict(protocolVersion=requested if requested in PROTOCOLS else PROTOCOLS[0],
                          capabilities=dict(tools={}), serverInfo=INFO)
        elif not modern and self.phase != "ready":
            return error(-32602, "Initialize first")
        elif method == "tools/list":
            result = dict(tools=list(self.service.tools.values()))
        elif method == "tools/call":
            if (not isinstance(params.get("name"), str) or params["name"] not in self.service.tools
                    or not params.keys() <= {"name", "arguments", "_meta"}):
                return error(-32602, "Unavailable tool")
            try:
                data = self.service.call(params["name"], params.get("arguments", {}))
                result = dict(content=[dict(type="text", text=json.dumps(data))], structuredContent=data)
            except ERRORS:
                result = dict(content=[dict(type="text", text="Check arguments, permissions and revisions.")],
                              isError=True)
        else:
            return error(-32601, "Method not found")
        if modern:
            if method in ("tools/list", "server/discover"):
                result.update(ttlMs=0, cacheScope="private")
            result.update(resultType="complete", _meta={META + "serverInfo": INFO})
        return dict(jsonrpc="2.0", id=identifier, result=result)


def main(argv=None, *, service_factory=Service):
    argv = sys.argv[1:] if argv is None else argv
    try:
        require(len(argv) >= 2, "Missing agent options.")
        service = service_factory(argv[0])
        if argv[1:] == ["stdio"]:
            server = Stdio(service)
            while True:
                line = sys.stdin.buffer.readline(MAX_INPUT + 1)
                if not line:
                    return
                require(len(line) <= MAX_INPUT and line.endswith(b"\n"), "Invalid frame.")
                response = server.respond(line)
                if response:
                    print(json.dumps(response), flush=True)
        elif argv[1:] == ["list"]:
            print(json.dumps(list(service.tools.values())))
        elif len(argv) == 3 and argv[1] == "call":
            print(json.dumps(service.call(argv[2], decode(sys.stdin.buffer.read(MAX_INPUT + 1)))))
        else:
            raise Refusal("Unknown operation.")
    except ERRORS:
        sys.exit("Check private configuration, tool arguments and revisions. Usage: agents CONFIG list|stdio|call TOOL")


if __name__ == "__main__":
    main()
