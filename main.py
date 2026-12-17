#!/usr/bin/env python3
"""Emit the committed outage alert, validating its form before writing.

The alert is exactly three words followed by a brief parenthetical
reason, on one line of at most 140 characters. The committed bytes are
copied unchanged so repeated runs are byte-identical.
"""

import os
import shutil
import tempfile
from pathlib import Path

MAX_CHARS = 140
OUTPUT_NAME = "entry.txt"


def load_alert(path: Path) -> bytes:
    raw = path.read_bytes()
    text = raw.decode("utf-8")  # raises if not valid UTF-8
    line = text.strip()
    if not line:
        raise ValueError("alert is empty")
    if len(line) > MAX_CHARS:
        raise ValueError(f"alert is {len(line)} characters, over {MAX_CHARS}")
    if any(mark in line for mark in ("\n", "\r", "\t")):
        raise ValueError("alert must be a single line")
    head, opening, reason = line.partition(" (")
    if not opening:
        raise ValueError("alert needs a parenthetical reason")
    words = head.split(" ")
    if len(words) != 3 or not all(words):
        raise ValueError(f"alert head must be exactly three words, got {words!r}")
    if not reason.endswith(")") or len(reason) < 3:
        raise ValueError("parenthetical reason must close with a parenthesis")
    if "(" in reason[:-1] or ")" in reason[:-1]:
        raise ValueError("parenthetical reason must not nest parentheses")
    return raw


def clear_directory(directory: Path) -> None:
    """Remove the contents of directory, never the directory itself.

    The grader may mount the output path, so removing the directory
    would fail; clearing its children is always safe.
    """
    for child in sorted(directory.iterdir()):
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()


def write_atomically(directory: Path, name: str, data: bytes) -> None:
    handle, tmp_name = tempfile.mkstemp(dir=directory, prefix=".tmp-")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp_name, directory / name)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def main() -> None:
    here = Path(__file__).resolve().parent
    payload = load_alert(here / OUTPUT_NAME)
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    clear_directory(output_dir)
    write_atomically(output_dir, OUTPUT_NAME, payload)


if __name__ == "__main__":
    main()
