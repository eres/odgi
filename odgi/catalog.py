"""Reviewed Responses capabilities and routing preferences, independent of discovery."""
from datetime import datetime, timezone
from importlib import resources
import json
import math
import os
from pathlib import Path
import re
import time

from . import advice, store

LEVELS = {"none", "low", "medium", "high", "xhigh", "max"}
PROFILES = {"daily", "economy", "editorial", "advanced", "complex"}


def validate(data):
    def check(ok):
        if not ok:
            raise ValueError("Invalid model registry")

    check(type(data) is dict and set(data) == {"version", "efforts", "responses", "usd_per_million", "policy"})
    check(type(data["version"]) is int and data["version"] == 1)
    check(all(type(data[k]) is dict for k in data if k != "version"))
    specs = data["responses"]
    for levels in data["efforts"].values():
        check(type(levels) is list and all(type(v) is str and v in LEVELS for v in levels)
              and len(set(levels)) == len(levels))
    for name, spec in specs.items():
        check(re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,127}", name))
        check(type(spec) is dict and set(spec) == {"context", "output", "vision", "effort"})
        check(type(spec["vision"]) is bool and type(spec["effort"]) is str and spec["effort"] in data["efforts"])
        check(type(spec["context"]) is int and type(spec["output"]) is int
              and 128 <= spec["output"] <= spec["context"] <= 100_000_000)
    for name, rates in data["usd_per_million"].items():
        check(name in specs and type(rates) is list and len(rates) == 2
              and all(type(v) in (int, float) and 0 < v < 1_000_000 and math.isfinite(v) for v in rates))
    check(set(data["policy"]) == PROFILES)
    for order in data["policy"].values():
        check(type(order) is list and all(type(n) is str and n in specs for n in order)
              and len(order) == len(set(order)))
    return data


def load():
    path = os.environ.get("ODGI_MODEL_REGISTRY")
    if path:
        source = Path(path)
        store.owned(source)
        store.require(source.is_absolute(), "Usa una ruta absoluta para el registro.")
    else:
        source = resources.files("odgi").joinpath("models.json")
    return validate(json.loads(source.read_bytes(), object_pairs_hook=advice.unique))


def resolve(provider, rows, registry, excluded):
    """Only exact, priced, available IDs can enter either selector."""
    prefix = "openai/" if provider == "vercel" else ""
    result = []
    today = datetime.now(timezone.utc).date().isoformat()
    for row in rows:
        identifier = row["id"]
        name = identifier.removeprefix(prefix)
        spec = registry["responses"].get(name)
        rates = registry["usd_per_million"].get(name)
        if (row.get("status", "active") not in ("active", "available") or row.get("retired")
                or row.get("available") is False
                or (row.get("shutdown_date") and row["shutdown_date"][:10] <= today)
                or (row.get("shutdown_at") and row["shutdown_at"] <= time.time())):
            excluded[identifier] = "Retirado o no disponible"
        elif not identifier.startswith(prefix) or not spec:
            excluded[identifier] = "Compatibilidad sin verificar"
        elif not rates:
            excluded[identifier] = "Tarifa desconocida"
        else:
            efforts = registry["efforts"][spec["effort"]]
            if provider == "vercel":
                if "reasoning_options" in row:
                    offered = [v for option in row["reasoning_options"] if option["type"] == "effort"
                               for v in option["values"]]
                    efforts = [v for v in efforts if v in offered]
                if "pricing" in row:
                    try:
                        rates = [float(row["pricing"][k]) * 1e6 for k in ("input", "output")]
                        if not all(0 < v < 1e6 for v in rates):
                            raise ValueError
                    except (ValueError, KeyError, TypeError, OverflowError):
                        excluded[identifier] = "Tarifa desconocida"
                        continue
            rank = {k: order.index(name) for k, order in registry["policy"].items() if name in order}
            result.append(dict(provider=provider, id=identifier, efforts=efforts, rates=rates, rank=rank,
                               vision=spec["vision"], context=spec["context"], output=spec["output"]))
    return result
