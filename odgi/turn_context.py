"""Build one scoped, bounded text request from current custody records."""
import json
import re

from . import classification as c
from .store import digest, encode


def options(work, pins):
    result = {}

    def add(label, text, local=False):
        if text:
            local = local or work.get("localOnly", False)
            key = digest(encode([label, text, local]))
            result[key] = dict(label=label, text=text, local=local)

    if work["briefs"]:
        b = work["briefs"][-1]
        add("Brief · v" + str(len(work["briefs"])), "\n".join(filter(None, (b["name"], b["intent"], b["scope"]))))
    for item in work["sources"]:
        add(item["name"] + " · " + item["revision"][:8], item["text"])
    for key, item in work["artifacts"].items():
        for i, v in enumerate(item["versions"], 1):
            add(f'{item["name"]} · v{i} · {v["revision"][:8]}', v["text"])
        if key in work["drafts"]:
            add(item["name"] + " · borrador", work["drafts"][key]["text"])
    for pin in pins:
        if pin["id"].startswith("native:"):
            add(pin["id"] + " · " + pin["revision"][:8], json.dumps(pin["fields"], ensure_ascii=False), True)
    for i, msg in enumerate(work["messages"][-6:], max(1, len(work["messages"])-5)):
        add(f'Mensaje {i} · {msg["author"]}', msg["text"], True)
    return result


def followup(text):
    return bool(re.search(r"\b(anterior(?:es)?|previa|hazlo|retoma|continua|segundo punto|primera revision|"
                          r"comparalo|traducelo|tambien|otra vez|repite|haz lo mismo|lo mismo|y si|y el|y la|that one|it again|mas breve|acortalo|explicame el|ahora|previous|last answer|"
                          r"second point|first revision|continue|pick up|shorter|make it|translate (it|that)|"
                          r"explain that|do it|same again|that response|your answer|try again)\b", c.normalize(text)))


def build(context):
    text, items = context["text"], context["items"]
    parts, recipient = [], None
    local = context.get("localOnly", False) or c.private(text)
    for item in items:
        parts.append(item["label"] + "\n" + item["text"])
        local |= item["local"] or c.private(item["text"]) or c.private(item["label"])
    if followup(text) and not any(item["label"].startswith("Mensaje ") for item in items):
        previous = context["previous"]
        if previous and previous["author"] in ("model", "native"):
            route = previous.get("route", {})
            recipient = route.get("provider")
            prior = previous["text"]
            local |= not route.get("shareable") or c.private(prior)
            point = re.search(r"(?ms)^\s*2[.)] .*?(?=^\s*3[.)] |\Z)", prior)
            if point and re.search("segundo punto|second point", c.normalize(text)):
                prior = point.group().strip()
            parts.append("Respuesta anterior\n" + prior)
        elif not items:
            return None, True, None
        if re.search(r"primera revision|first revision", c.normalize(text)) and not any(
                " · v1 · " in item["label"] for item in items):
            return None, True, None
    prompt = "\n\n".join([*parts, "Solicitud\n" + text]) if parts else text
    return prompt if len(prompt) <= 12000 else None, local, recipient


def status(context):
    query = c.normalize(context["text"])
    if not re.search(r"quedamos|falta por decidir|aprobamos|estoy trabajando|siguiente paso|cambios.*pendientes|"
                     r"did we (decide|leave off|approve)|next step|still pending|working on", query):
        return None
    b = context["brief"]
    lines = [context["name"] + " · " + b.get("status", "General")]
    if b.get("intent"):
        lines.append("Objetivo · " + b["intent"])
    if b.get("decisions"):
        lines.append("Decisiones anotadas en el Brief · " + b["decisions"])
    decisions = [p for p in context["pins"] if p.get("kind") == "decision" and p["id"].startswith("native:")]
    for pin in decisions[:5]:
        lines.append(f'{pin["status"]} · {pin["fields"]["choice"]}')
    if not b.get("decisions") and not any(p["status"] == "decided" for p in decisions):
        lines.append("Sin decisiones confirmadas en los registros consultados.")
    if b.get("humanApproval"):
        lines.append("Nota de revisión humana · " + b["humanApproval"])
    recovered = context.get("recovery")
    if recovered:
        text = recovered["text"]
        lines.append(f'Recuperación · v{recovered["version"]} · {recovered["revision"][:12]}')
        blocks = text.split("\n\n")
        keep = [block for block in blocks if block.startswith(("Objetivo ·", "Pendientes\n",
                "Decisiones citadas por verificar\n", "Incertidumbres\n"))]
        lines.append("\n".join(keep)[:1800] if keep else text[:1400])
    if (context["previous"] and context["previous"]["author"] != "recovery"
            and re.search("quedamos|leave off", query)):
        prev = context["previous"]
        role = {"human": "Nota", "model": "Sugerencia", "native": "Consulta", "proposal": "Propuesta"}
        lines.append(role.get(prev["author"], "Mensaje") + " · " + prev["text"][:300])
    lines.extend(context["activity"])
    if not context.get("recovery") and (not context["activity"] or re.search("siguiente paso|next step", query)):
        lines.append("Sin próximos pasos registrados.")
    return "\n".join(lines)[:6000]
