"""Strict byte boundary and interpreter for the fixed Core 0.4 wire schema only."""
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "protocol" if (HERE / "protocol").exists() else HERE.parent / "architecture"
SCHEMA = json.loads((PROTOCOL / "odgi-0.4.schema.json").read_bytes())
MAX = 2**53 - 1
TYPES = {"integer": int, "string": str, "array": list, "object": dict, "null": type(None)}


def reject(_):
    raise ValueError("invalid token")


def integer(token):
    if token.startswith("-") or len(token) > 16 or int(token) > MAX:
        reject(token)
    return int(token)


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        reject(None)
    return result


def scalars(value):
    if isinstance(value, str):
        value.encode("utf-8", "strict")
    elif isinstance(value, list):
        for item in value:
            scalars(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            scalars(key)
            scalars(item)


def matches(x, rule):
    """Only keywords and local references used by the pinned wire document."""
    if "$ref" in rule:
        return matches(x, SCHEMA["$defs"][rule["$ref"].split("/")[-1]])
    if "type" in rule and type(x) is not TYPES[rule["type"]]:
        return False
    if ("const" in rule and x != rule["const"]) or ("enum" in rule and x not in rule["enum"]):
        return False
    if "oneOf" in rule and sum(matches(x, r) for r in rule["oneOf"]) != 1:
        return False
    if "anyOf" in rule and not any(matches(x, r) for r in rule["anyOf"]):
        return False
    if "not" in rule and matches(x, rule["not"]):
        return False
    if isinstance(x, dict):
        fields = rule.get("properties", {})
        if not x.keys() >= set(rule.get("required", [])):
            return False
        if rule.get("additionalProperties") is False and x.keys() - fields.keys():
            return False
        if any(not matches(x[k], fields[k]) for k in x.keys() & fields.keys()):
            return False
    elif isinstance(x, list):
        if len(x) > rule.get("maxItems", MAX):
            return False
        if "items" in rule and not all(matches(i, rule["items"]) for i in x):
            return False
        if "contains" in rule and not any(matches(i, rule["contains"]) for i in x):
            return False
    elif isinstance(x, str):
        if not rule.get("minLength", 0) <= len(x) <= rule.get("maxLength", MAX):
            return False
        if "pattern" in rule and not re.search(rule["pattern"], x):
            return False
    elif type(x) is int and not rule.get("minimum", 0) <= x <= rule.get("maximum", MAX):
        return False
    if "if" in rule:
        branch = "then" if matches(x, rule["if"]) else "else"
        if not matches(x, rule.get(branch, {})):
            return False
    return all(matches(x, r) for r in rule.get("allOf", []))


def parse(data, endpoint):
    try:
        obj = json.loads(data.decode("utf-8", "strict"), object_pairs_hook=unique,
                         parse_float=reject, parse_int=integer, parse_constant=reject)
        scalars(obj)
    except (ValueError, RecursionError):
        return "invalid", None
    if not isinstance(obj, dict) or not isinstance(obj.get("v"), str):
        return "invalid", None
    if obj["v"] != "0.4":
        return "unsupported", None
    if not matches(obj, SCHEMA["$defs"][endpoint]):
        return "invalid", None
    return None, obj
