"""`python -m outfit_planner.check <dir>`: validate <dir>/outfits.json against the folder."""

from __future__ import annotations

import sys
from pathlib import Path

from outfit_planner.manifest import check


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m outfit_planner.check <garderobe-dir>", file=sys.stderr)
        return 2
    directory = Path(args[0])
    if not directory.is_dir():
        print(f"not a directory: {directory}", file=sys.stderr)
        return 2
    problems = check(directory)
    for problem in problems:
        print(problem)
    if problems:
        print(f"{len(problems)} problem(s) found", file=sys.stderr)
        return 1
    print("outfits.json OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
