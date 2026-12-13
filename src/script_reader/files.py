"""File access for the browser UI, confined to one root folder (the user's home)."""
from __future__ import annotations

from pathlib import Path

TEXT_SUFFIXES = (".txt", ".md")


class FileAccessError(Exception):
    pass


class OutsideRoot(FileAccessError):
    pass


def inside(path: str, root: Path) -> Path:
    p = Path(path).expanduser().resolve()
    r = root.resolve()
    if p != r and not p.is_relative_to(r):
        raise OutsideRoot("outside your home folder")
    return p


def list_dir(path: str | None, root: Path) -> dict:
    d = inside(path, root) if path else root.resolve()
    if not d.is_dir():
        raise FileAccessError(f"not a folder: {d}")
    try:
        children = list(d.iterdir())
    except OSError as e:
        raise FileAccessError(f"cannot read {d}: {e.strerror}") from None
    dirs, files = [], []
    for c in children:
        if c.name.startswith("."):
            continue
        if c.is_dir():
            dirs.append(c)
        elif c.is_file() and c.suffix.lower() in TEXT_SUFFIXES:
            files.append(c)
    key = lambda c: c.name.casefold()  # noqa: E731
    entries = [{"name": c.name, "path": str(c), "kind": "dir"} for c in sorted(dirs, key=key)]
    entries += [{"name": c.name, "path": str(c), "kind": "file"} for c in sorted(files, key=key)]
    return {
        "path": str(d),
        "parent": None if d == root.resolve() else str(d.parent),
        "entries": entries,
    }


def read_text(path: str, root: Path) -> str:
    p = inside(path, root)
    if p.suffix.lower() not in TEXT_SUFFIXES:
        raise FileAccessError(f"only {' and '.join(TEXT_SUFFIXES)} files can be opened")
    if not p.is_file():
        raise FileAccessError(f"no such file: {p}")
    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise FileAccessError(f"not a UTF-8 text file: {p}") from None
    except OSError as e:
        raise FileAccessError(f"cannot read {p}: {e.strerror}") from None


def write_text(path: str, text: str, root: Path) -> str:
    p = inside(path, root)
    if p.suffix.lower() not in TEXT_SUFFIXES:
        raise FileAccessError(f"Scripts are saved as {' or '.join(TEXT_SUFFIXES)} files")
    if not p.parent.is_dir():
        raise FileAccessError(f"no such folder: {p.parent}")
    try:
        p.write_text(text, encoding="utf-8")
    except OSError as e:
        raise FileAccessError(f"cannot write {p}: {e.strerror}") from None
    return str(p)


def render_target(path: str, root: Path) -> Path:
    """The open Script's path, checked before a full render writes its Recording next to it."""
    p = inside(path, root)
    if not p.parent.is_dir():
        raise FileAccessError(f"the folder of {p.name} no longer exists; use Save as… first")
    return p
