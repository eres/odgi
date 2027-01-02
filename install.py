"""Build one self-contained offline executable in a new file."""
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo

from package import verified

MODULES = ("__init__", "exchange", "store", "project", "starter", "advice", "foundation", "sources", "dgf", "interaction", "memory", "intelligence", "agents", "ui", "initiatives", "recovery", "turn_context", "classification", "catalog", "credentials", "providers", "chatgpt", "routing", "experience", "service_links", "workspace")
ASSETS = ["odgi/web/" + name for name in ("index.html", "app.js", "interaction.js", "pcm.js", "foundation.js", "sources.js", "style.css", "workspace.html", "workspace.css", "workspace.js", "experience.js", "services.js", "routing.js")]


def install(path):
    files = verified(Path(__file__).resolve().parent)
    with path.open("xb") as out:
        out.write(b'#!/bin/sh\nexec python3 -I -B "$0" "$@"\n')
        with ZipFile(out, "w") as app:
            def write(name, data):
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                app.writestr(entry, data)

            for name in [f"odgi/{module}.py" for module in MODULES] + ASSETS + ["odgi/models.json", "NOTICE", "LICENSE"]:
                write(name, files[name])
            for name in files:
                if name.startswith("docs/practice/"):
                    write("odgi/" + name, files[name])
            write("__main__.py", "from odgi.project import main\nmain()\n")
    path.chmod(0o755)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 -B install.py NEW-PATH/odgi")
    install(Path(sys.argv[1]))
