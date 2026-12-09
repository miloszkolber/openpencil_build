#!/usr/bin/env python3
"""Download and extract the resolved OpenPencil release source archive."""
import argparse
from copy import copy
import json
import shutil
import tarfile
import tempfile
import urllib.request
from pathlib import Path, PurePosixPath


def safe_members(archive):
    """Strip the archive root and materialize links to regular in-tree files."""
    entries = {}
    for member in archive.getmembers():
        parts = PurePosixPath(member.name).parts
        if member.name.startswith("/") or ".." in parts or not parts:
            raise ValueError(f"Unsafe archive member: {member.name}")
        if parts in entries or not (member.isdir() or member.isreg() or member.issym()):
            raise ValueError(f"Unsafe or duplicate archive member: {member.name}")
        if len(parts) == 1 and not member.isdir():
            raise ValueError("Release archive root must be a directory")
        entries[parts] = member
    if len({parts[0] for parts in entries}) != 1:
        raise ValueError("Release archive must have one root directory")
    for parts, member in entries.items():
        if len(parts) == 1:
            continue
        if member.issym():
            target = PurePosixPath(member.linkname)
            resolved = list(parts[:-1])
            if target.is_absolute() or not target.parts:
                raise ValueError(f"Unsafe archive link: {member.name}")
            for part in target.parts:
                if part == "..":
                    if len(resolved) == 1:
                        raise ValueError(f"Unsafe archive link: {member.name}")
                    resolved.pop()
                else:
                    resolved.append(part)
            source = entries.get(tuple(resolved))
            if source is None or not source.isreg():
                raise ValueError(f"Archive link does not target a regular file: {member.name}")
        else:
            source = member
        entry = copy(source)
        entry.name = str(PurePosixPath(*parts[1:]))
        entry.mode &= 0o755
        yield entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", default=".build/release.json")
    parser.add_argument("--destination", default=".build/source")
    args = parser.parse_args()

    release = json.loads(Path(args.release).read_text(encoding="utf-8"))
    url = release["archive_url"]
    version = release["version"]
    destination = Path(args.destination)
    with tempfile.TemporaryDirectory(dir=destination.parent if destination.parent.exists() else ".") as temporary:
        archive_path = Path(temporary) / "source.tar.gz"
        with urllib.request.urlopen(url, timeout=120) as response, archive_path.open("wb") as output:
            shutil.copyfileobj(response, output)
        with tarfile.open(archive_path, "r:gz") as archive:
            members = list(safe_members(archive))
            if destination.exists():
                shutil.rmtree(destination)
            destination.mkdir(parents=True)
            for member in members:
                path = destination / member.name
                if member.isdir():
                    path.mkdir(parents=True, exist_ok=True)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with archive.extractfile(member) as content, path.open("xb") as output:
                        shutil.copyfileobj(content, output)
                    path.chmod(member.mode)
    package = json.loads((destination / "package.json").read_text(encoding="utf-8"))
    if package.get("version") != version:
        raise SystemExit(
            f"Source version {package.get('version')} does not match release {version}"
        )
    print(f"Extracted OpenPencil {version} to {destination}")


if __name__ == "__main__":
    main()
