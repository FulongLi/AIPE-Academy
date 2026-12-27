"""Run one part of the test suite: `python scripts/run_test_part.py 2 4` runs the second of four parts.

The whole suite is `python -m unittest discover -s tests`, and that is what a developer runs. CI runs the same tests
as several parts side by side, so that a head is checked in a fraction of the time. The parts are the test files of
`tests/` in the order of their names, dealt out in turn: every file is in exactly one part, whatever files are added,
and the parts together are the suite.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"


def test_files() -> list[str]:
    """The files that `unittest discover -s tests` finds, in the order of their names."""
    return sorted(path.name for path in TESTS.glob("test*.py"))


def part_files(part: int, parts: int) -> list[str]:
    if parts < 1 or not 1 <= part <= parts:
        raise ValueError(f"part {part} of {parts}: the part is a number from 1 to the number of parts")
    return test_files()[part - 1::parts]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("part", type=int, help="which part, counted from 1")
    parser.add_argument("parts", type=int, help="how many parts the suite is dealt into")
    parser.add_argument("--list", action="store_true", help="print the files of the part and run nothing")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    try:
        files = part_files(args.part, args.parts)
    except ValueError as error:
        parser.error(str(error))
    if args.list:
        print("\n".join(files))
        return 0
    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite(loader.discover(str(TESTS), pattern=name) for name in files)
    result = unittest.TextTestRunner(verbosity=2 if args.verbose else 1).run(suite)
    return 0 if result.wasSuccessful() and result.testsRun else 1


if __name__ == "__main__":
    sys.exit(main())
