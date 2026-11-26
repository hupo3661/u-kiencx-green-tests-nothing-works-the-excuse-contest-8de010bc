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
"""

import os
import sys

LINE = "The tests are green because they only check the happy path, and this app has never once been happy."

MAX_CHARS = 140


def validate(line: str) -> None:
    """Fail loudly rather than shipping an entry the gate would refuse."""
    if not line.strip() or len(line) > MAX_CHARS:
        sys.exit(f"entry line fails the 1-{MAX_CHARS} char gate ({len(line)} chars)")
    if "\n" in line.strip():
        sys.exit("entry line must be a single line")


def write_entry(line: str, path: str | None = None) -> str:
    """Write the line to the entry file and return the path used.

    The grader runs the program in a sandbox where the entry goes to
    /output/entry.txt. OUTPUT_PATH lets a local run point at a scratch
    file instead, so verification never touches the graded path.
    """
    target = path or os.environ.get("OUTPUT_PATH", "/output/entry.txt")
    parent = os.path.dirname(target)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write(line)
    return target


def main() -> None:
    validate(LINE)
    write_entry(LINE)
    print(LINE)


if __name__ == "__main__":
    main()
