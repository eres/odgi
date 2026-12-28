"""Account-local custody. No project file contains permissions or hold state."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import stat
import tempfile
from contextlib import contextmanager


class Refusal(Exception):
    pass


def require(ok, message):
    if not ok:
        raise Refusal(message)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def local(name):
    path = Path(name)
    require(name.strip() and name.isprintable() and path.parts and not path.is_absolute() and ".." not in path.parts
            and not any(p.lower() in (".git", ".odgi") for p in path.parts),
            "Choose a relative file outside .git and .odgi.")
    path = Path.cwd() / path
    require(path.resolve() == path, "Use ordinary paths without links.")
    return path


def independent(name, documents):
    result = local(name)
    for doc in documents:
        target = local(doc)
        if target == result or (result.exists() and target.exists() and target.samefile(result)):
            return False
    return True


def observe(name):
    path = local(name)
    if not path.is_file():
        return None
    return path.read_bytes()


def sync_dir(folder):
    fd = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic(path, data, replace=False, mode=None):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            if mode is not None:
                os.fchmod(f.fileno(), mode)
            os.fsync(f.fileno())
            if replace:
                os.replace(temp, path)
            else:
                os.link(temp, path)
            sync_dir(path.parent)
        finally:
            temp.unlink(missing_ok=True)


def owned(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    require(kind(info.st_mode) and info.st_uid == os.geteuid() and not info.st_mode & 0o077,
            "Private state requires your account and owner-only permissions.")


def location():
    root = Path.cwd()
    require(not any(part.casefold() in (".git", ".odgi") for part in root.parts),
            "Choose a project outside metadata folders.")
    home = Path.home().resolve()
    private = home / ".odgi-local"
    require(private != root and private not in root.parents, "Keep custody outside projects.")
    require(home != root and root not in home.parents and root.stat().st_uid == os.geteuid(),
            "Use an owned project directory separate from your home directory.")
    return home / ".odgi-local" / digest(os.fsencode(root))


MARKER = Path(".odgi") / "project.json"
RECOVER = "Custody unavailable. Restore this project and matching private state from a verified backup."


def binding():
    info = Path.cwd().stat()
    return [str(Path.cwd()), info.st_dev, info.st_ino, os.geteuid()]


def initial(name, plan):
    return dict(version=1, binding=binding(), name=name, token=secrets.token_hex(16),
                plan=plan, ready=False, choices={}, events=[], incoming={}, outgoing={}, rule=None)


def marker(state):
    return encode(dict(name=state["name"], project=state["token"])) + b"\n"


def save(state, new=False):
    data = encode(state)
    atomic(location(), digest(data).encode() + b"\n" + data, replace=not new)


def load():
    path = location()
    require(path.exists(), RECOVER)
    owned(path)
    checksum, _, data = path.read_bytes().partition(b"\n")
    require(checksum == digest(data).encode(), RECOVER)
    state = json.loads(data)
    require(state["version"] in (1, 2, 3, 4) and state["binding"] == binding(), RECOVER)
    return state


def verify_marker(state):
    require(MARKER.resolve() == Path.cwd() / MARKER and MARKER.is_file()
            and MARKER.read_bytes() == marker(state), RECOVER)


@contextmanager
def locked(setup=False):
    path = location()
    if setup:
        path.parent.mkdir(mode=0o700, exist_ok=True)
    require(path.parent.exists(), RECOVER)
    owned(path.parent, True)
    lock = path.with_suffix(".lock")
    with lock.open("a+b" if setup else "r+b") as f:
        owned(lock)
        fcntl.flock(f, fcntl.LOCK_EX)
        if setup:
            yield None
        else:
            state = load()
            require(state["ready"], "Setup interrupted. Repeat the original setup.")
            verify_marker(state)
            yield state


def initialize(name, plan, apply=None, unchanged=None):
    with locked(True):
        if unchanged:
            require(unchanged(), "Setup changed since preview. Review again.")
        path = location()
        if path.exists():
            state = load()
            require((state["name"], state["plan"]) == (name, plan), "Conflicting setup. Keep the original settings.")
            if state["ready"]:
                verify_marker(state)
                return "unchanged"
        else:
            require(not MARKER.parent.exists() and not MARKER.parent.is_symlink(), RECOVER)
            state = initial(name, plan)
            save(state, new=True)
        require(not MARKER.parent.is_symlink(), RECOVER)
        MARKER.parent.mkdir(exist_ok=True)
        if not MARKER.exists():
            atomic(MARKER, marker(state))
        verify_marker(state)
        if apply:
            apply(state)
        state["ready"] = True
        save(state)
        return "initialized"
