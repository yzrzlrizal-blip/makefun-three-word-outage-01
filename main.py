#!/usr/bin/env python3
"""Pager Achieved Sentience: deliver the three-word outage alert.

Revision of the first version, which simply copied entry.txt across.
That entry was rejected after its graded run: the copied file landed
with mode 0600, so the grader could not read it back. This version
keeps the same alert but treats delivery as the real job:

* it checks the committed text against the gate before writing
  (UTF-8, exactly one non-empty line, comfortably inside the length
  cap), so a corrupted entry fails loudly here instead of silently
  in grading;
* it writes through a temporary file in the output directory and
  renames it into place, so entry.txt is never seen half-written;
* it chmods the result 0644 (and the directory 0755 where allowed)
  before exiting, because a temp file starts life 0600 and the
  reader of the output is not necessarily this process's user.

The output is a byte-for-byte copy of the committed entry.txt, so
repeated runs are deterministic.
"""

import os
import sys
import tempfile
from pathlib import Path

MAX_CHARS = 200


def read_entry(source: Path) -> bytes:
    """Return the committed entry bytes after checking the gate."""
    raw = source.read_bytes()
    text = raw.decode("utf-8")  # raises if the entry is not UTF-8
    line = text.strip()
    if not line:
        raise ValueError("entry.txt is empty")
    if "\n" in line or "\r" in line:
        raise ValueError("entry.txt must be a single line")
    if len(line) > MAX_CHARS:
        raise ValueError(f"entry.txt is {len(line)} chars, over {MAX_CHARS}")
    return raw


def deliver(raw: bytes, target_dir: Path) -> Path:
    """Write raw to target_dir/entry.txt atomically and readable."""
    target_dir.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=target_dir, prefix=".entry-")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
        # mkstemp creates its file 0600; the grader reads as another
        # user, so widen the mode before the rename publishes it.
        os.chmod(tmp_name, 0o644)
        target = target_dir / "entry.txt"
        os.replace(tmp_name, target)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    os.chmod(target, 0o644)
    try:
        os.chmod(target_dir, 0o755)
    except OSError:
        pass  # a mounted output directory may refuse chmod
    return target


def main() -> int:
    here = Path(__file__).resolve().parent
    raw = read_entry(here / "entry.txt")
    out = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    deliver(raw, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
