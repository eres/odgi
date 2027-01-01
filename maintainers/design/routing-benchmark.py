"""Run from the source root with PYTHONPATH=. and one already installed local tag."""
import json
from statistics import median
import sys
import time

from odgi import classification as c, providers

# Fixed before running. No product data or previous conversation attached.
CASES = [
    ("memory_retrieval", "¿Qué acordamos sobre lectura?"),
    ("memory_retrieval", "Local only, what did we decide about labels?"),
    ("memory_retrieval", "Recuerda el objetivo de la iniciativa"),
    ("navigation", "Abre el Brief"),
    ("navigation", "Go to settings"),
    ("classification", "Clasifica esto como hecho u opinión: parece lento."),
    ("classification", "Group these comments by topic: fast, hard to read."),
    ("summarization", "Resume en dos líneas: el jardín abre mañana a las diez."),
    ("summarization", "Keep this private. Give the gist of this paragraph."),
    ("summarization", "Ahora sintetiza lo anterior."),
    ("editorial_writing", "Redacta una introducción para el catálogo."),
    ("editorial_writing", "Make it warmer and shorter."),
    ("editorial_writing", "Dale un cierre menos solemne."),
    ("translation", "Traduce jardín al inglés."),
    ("translation", "Translate to Spanish: Quiet garden."),
    ("design_critique", "Evalúa la jerarquía de la portada."),
    ("design_critique", "What makes this layout hard to scan?"),
    ("visual_analysis", "Describe la captura adjunta."),
    ("visual_analysis", "Read the text in this image."),
    ("research", "Investiga estudios sobre lectura en móviles."),
    ("research", "Find published evidence on legibility."),
    ("governance_evaluation", "Solo local. ¿Cumple la propuesta la política de revisión?"),
    ("governance_evaluation", "Audit this change against our guidelines."),
    ("coding", "Corrige este código Python: print(1"),
    ("coding", "Write a CSS rule for headings."),
    ("complex_reasoning", "Razona cómo resolver dos restricciones contradictorias."),
    ("complex_reasoning", "Compare three scenarios and justify the trade-offs."),
    ("unknown", "¿Y eso?"),
    ("unknown", "Do the other one."),
    ("unknown", "Confidencial. ¿Qué tal?"),
]
if __name__ == "__main__":
    model = next(m for m in providers.discover("ollama", None, [sys.argv[1]]) if m["id"] == sys.argv[1])
    samples = []
    for i, (expected, text) in enumerate(CASES, 1):
        start = time.monotonic()
        rule = c.rules(text)
        elapsed = time.monotonic()
        result, usage = c.classify(model, text)
        duration = time.monotonic() - elapsed
        resident = providers.request("ollama", "/api/ps")["models"]
        sample = dict(id=i, expected=expected, rule=rule, predicted=result["task_type"],
                      clarify=result["needs_clarification"], confidence=result["confidence"],
                      local=c.private(text), rule_ms=1000*(elapsed-start), ms=duration*1000,
                      bytes=max((m["size_vram"] for m in resident if m["name"] == model["id"]), default=0),
                      **usage)
        samples.append(sample)
        print(json.dumps(sample), flush=True)
    for task in [*c.TASKS, "all"]:
        rows = [r for r in samples if task in (r["expected"], "all")]
        print(task, len(rows), *[sum(r[k] == r["expected"] for r in rows) for k in ("rule", "predicted")])
    print("median", {k: median(r[k] for r in samples) for k in ("ms", "rule_ms", "input", "output", "bytes")})
