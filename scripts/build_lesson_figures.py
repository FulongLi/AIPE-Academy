"""Draw the figures of every Foundations lesson whose figure script is built on scripts/lesson_figures.py.

Each script in SCRIPTS draws one folder under assets/foundations/ (figures, frames of interactive figures and their
manifests) from the numbers its labs compute, and can be run alone. This command runs them all, so that the build,
the workflow and the instructions name one command:

    python scripts/build_lesson_figures.py           write every folder
    python scripts/build_lesson_figures.py --check   fail if a committed file differs from the drawing code

A new figure script is added to SCRIPTS and nowhere else.
"""
from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

SCRIPTS = (
    "build_complex_figures",
    "build_resonance_figures",
    "build_field_figures",
    "build_signal_figures",
    "build_state_space_figures",
)


def labs() -> list[str]:
    """The labs the figure scripts draw from, as repository paths (the workflow runs each with its defaults)."""
    found = []
    for name in SCRIPTS:
        module = importlib.import_module(name)
        for value in vars(module).values():
            path = getattr(value, "__file__", None)
            if path and Path(path).resolve().parent == ROOT / "labs/foundations" and Path(path).name != "foundation_core.py":
                relative = Path(path).resolve().relative_to(ROOT).as_posix()
                if relative not in found:
                    found.append(relative)
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if a committed file differs from the drawing code")
    parser.add_argument("--labs", action="store_true", help="print the labs the figures are drawn from and stop")
    args = parser.parse_args()
    if args.labs:
        print("\n".join(labs()))
        return
    stale = []
    for name in SCRIPTS:
        module = importlib.import_module(name)
        outputs = module.build()
        for relative, text in outputs.items():
            target = ROOT / relative
            if args.check:
                if not target.exists() or target.read_text(encoding="utf-8") != text:
                    stale.append(relative)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8", newline="\n")
        expected = {Path(r).name for r in outputs}
        stale += [f"{module.OUT}/{p.name}" for p in sorted((ROOT / module.OUT).glob("*")) if p.is_file() and p.name not in expected]
        print(f"{name}: {len(outputs)} files in {module.OUT}")
    if args.check and stale:
        parser.error(f"Stale or unexpected files: {', '.join(stale)}; run python scripts/build_lesson_figures.py")


if __name__ == "__main__":
    main()
