#!/usr/bin/env python3
"""Green Tests, Nothing Works: The Excuse Contest.

Writes the one-line excuse to /output/entry.txt and prints it.

The line is judged on humour and freshness: it must be the excuse an AI
agent gives for why its unit tests are all green while nothing works,
funny on the first read, and fresh -- not the usual jab at mocks or
coverage numbers. The first draft's angle (tests written after the code)
is a bit technical and wordy, and it explains itself. The revised angle
is a single image: the tests only ever check the happy path, and the app
has never once been happy. It lands faster, needs no setup, and the
punchline doubles as the diagnosis -- the gap is not the tests, it is
that the app's real life is nothing like the path they check.

The entry line itself is frozen text: it is validated and written
byte-for-byte, never normalised, trimmed, or re-wrapped. What this
program adds around it is a small, strict pipeline -- validate, write
atomically, then read the file back and prove it matches -- so a bad
entry fails here instead of at the grading gate.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

# Frozen entry text. Do not edit: the graded line, character for character.
LINE = "The tests are green because they only check the happy path, and this app has never once been happy."

DEFAULT_OUTPUT = "/output/entry.txt"


@dataclass(frozen=True)
class EntryConfig:
    """Everything the pipeline needs, in one immutable place."""

    line: str
    max_chars: int = 140
    default_output: str = DEFAULT_OUTPUT

    @property
    def expected_bytes(self) -> bytes:
        return self.line.encode("utf-8")

    @property
    def expected_sha256(self) -> str:
        return hashlib.sha256(self.expected_bytes).hexdigest()


CONFIG = EntryConfig(line=LINE)


class EntryError(Exception):
    """The entry or the output file failed a check; exit non-zero."""


def _check_not_empty(line: str) -> str | None:
    """An empty entry has nothing to grade."""
    if not line.strip():
        return "entry line is empty"
    return None


def _check_length(line: str, max_chars: int) -> str | None:
    if len(line) > max_chars:
        return (
            f"entry line is {len(line)} chars, over the "
            f"{max_chars}-char limit"
        )
    return None


def _check_single_line(line: str) -> str | None:
    if "\n" in line or "\r" in line:
        return "entry line must be a single line"
    return None


def _check_no_surrounding_whitespace(line: str) -> str | None:
    if line != line.strip():
        return "entry line has leading or trailing whitespace"
    return None


def _check_no_control_chars(line: str) -> str | None:
    """Control characters would not survive the grading gate intact."""
    bad = sorted({repr(ch) for ch in line if not ch.isprintable()})
    if bad:
        return f"entry line contains control characters: {', '.join(bad)}"
    return None


def _check_entry_shape(line: str) -> str | None:
    """The line must keep both halves of its happy-path punchline."""
    if "happy path" not in line or "never once been happy" not in line:
        return "entry line lost its happy-path punchline"
    return None


def validate(config: EntryConfig) -> None:
    """Reject any entry the grading gate would refuse, with a reason."""
    line = config.line
    problems = [
        problem
        for problem in (
            _check_not_empty(line),
            _check_length(line, config.max_chars),
            _check_single_line(line),
            _check_no_surrounding_whitespace(line),
            _check_no_control_chars(line),
            _check_entry_shape(line),
        )
        if problem is not None
    ]
    if problems:
        raise EntryError("; ".join(problems))


def resolve_output(cli_output: str | None) -> Path:
    """CLI flag wins, then OUTPUT_PATH, then the graded default."""
    raw = cli_output or os.environ.get("OUTPUT_PATH") or CONFIG.default_output
    return Path(raw).expanduser()


def write_entry_atomic(config: EntryConfig, target: Path) -> Path:
    """Write the line atomically: temp file in the same dir, then rename.

    A half-written entry.txt is worse than no entry.txt, so the bytes
    only ever appear at the target path once they are complete.
    """
    if target.exists() and target.is_dir():
        raise EntryError(f"output path {target} is a directory, not a file")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(target.parent), prefix=target.name + ".", suffix=".tmp"
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(config.expected_bytes)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, target)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
    return target


def verify_written(config: EntryConfig, target: Path) -> None:
    """Read the file back and prove it is the entry, byte for byte."""
    actual = target.read_bytes()
    if actual != config.expected_bytes:
        raise EntryError(
            f"verification failed: {target} holds {len(actual)} bytes, "
            f"expected {len(config.expected_bytes)} bytes "
            f"(sha256 {hashlib.sha256(actual).hexdigest()[:12]}... "
            f"!= {config.expected_sha256[:12]}...)"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Write the Green Tests, Nothing Works entry to entry.txt."
    )
    parser.add_argument(
        "--output",
        default=None,
        help="destination file (default: $OUTPUT_PATH or /output/entry.txt)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        validate(CONFIG)
        target = resolve_output(args.output)
        write_entry_atomic(CONFIG, target)
        verify_written(CONFIG, target)
    except EntryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: cannot write entry: {exc}", file=sys.stderr)
        return 1
    print(CONFIG.line)
    print(
        f"wrote {len(CONFIG.line)} chars to {target} "
        f"(sha256 {CONFIG.expected_sha256[:12]}...)",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
