"""Verify or repack a reviewed distribution without including unrelated files."""
from hashlib import sha256
from pathlib import Path, PurePosixPath
import re
import sys
from zipfile import ZipFile, ZipInfo


def inventory(files):
    return "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())).encode()


def verified(directory):
    def read(name):
        path = directory / name
        if not path.is_file() or path.resolve() != path:
            raise ValueError("Expected an ordinary file: " + name)
        return path.read_bytes()

    manifest = read("SHA256SUMS")
    files = {}
    for line in manifest.decode("ascii").splitlines():
        digest, name = line.split("  ", 1)
        if (not re.fullmatch(r"[\w./-]+", name) or name.startswith("/") or ".." in PurePosixPath(name).parts
                or name in files or name == "SHA256SUMS"):
            raise ValueError("Invalid path: " + name)
        data = read(name)
        if sha256(data).hexdigest() != digest:
            raise ValueError("Checksum failed: " + name)
        files[name] = data
    if not files or manifest != inventory(files):
        raise ValueError("Malformed inventory")
    files["SHA256SUMS"] = manifest
    return files


def build(destination, files):
    with ZipFile(destination, "x") as archive:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name, date_time=(2026, 12, 17, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    with ZipFile(destination) as archive:
        if archive.namelist() != sorted(files) or any(archive.read(n) != data for n, data in files.items()):
            raise ValueError("Archive verification failed")
    print(len(files), "files | SHA-256", sha256(destination.read_bytes()).hexdigest())


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit("Usage: python3 package.py [NEW-ARCHIVE.zip]")
    files = verified(Path(__file__).resolve().parent)
    print("Verified", len(files) - 1, "files against SHA256SUMS")
    if len(sys.argv) == 2:
        build(Path(sys.argv[1]), files)
