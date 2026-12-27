"""The parts CI runs side by side are together the whole suite, and the workflow runs every one of them."""
import importlib.util
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_test_part", ROOT / "scripts/run_test_part.py")
parts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parts)


class SuiteParts(unittest.TestCase):
    def workflow(self) -> str:
        return (ROOT / ".github/workflows/validate.yml").read_text(encoding="utf-8")

    def test_every_test_file_is_in_exactly_one_part(self):
        found = sorted(path.name for path in (ROOT / "tests").glob("test*.py"))
        self.assertEqual(parts.test_files(), found)
        self.assertIn(Path(__file__).name, found)
        for count in (1, 3, 4, 7):
            dealt = [name for part in range(1, count + 1) for name in parts.part_files(part, count)]
            self.assertEqual(sorted(dealt), found, count)
            self.assertEqual(len(dealt), len(set(dealt)), count)
            sizes = [len(parts.part_files(part, count)) for part in range(1, count + 1)]
            self.assertLessEqual(max(sizes) - min(sizes), 1, count)

    def test_a_part_that_does_not_exist_is_refused(self):
        for part, count in ((0, 4), (5, 4), (1, 0)):
            with self.assertRaises(ValueError):
                parts.part_files(part, count)
            run = subprocess.run([sys.executable, str(ROOT / "scripts/run_test_part.py"), str(part), str(count)], capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)

    def test_the_workflow_runs_every_part_and_no_other_way_of_running_the_suite(self):
        text = self.workflow()
        listed = re.search(r"^\s+part: \[([0-9, ]+)\]$", text, flags=re.M)
        self.assertIsNotNone(listed)
        numbers = [int(n) for n in listed.group(1).split(",")]
        command = re.search(r"python scripts/run_test_part\.py \$\{\{ matrix\.part \}\} (\d+)", text)
        self.assertIsNotNone(command)
        self.assertEqual(numbers, list(range(1, int(command.group(1)) + 1)))
        self.assertIn("fail-fast: false", text)                    # a part that fails does not hide what the others find
        self.assertNotIn("unittest discover", "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#")))

    def test_a_head_is_checked_once(self):
        text = self.workflow()
        self.assertIn("on: [push, pull_request, workflow_dispatch]", text)
        condition = "if: github.event_name != 'pull_request' || github.event.pull_request.head.repo.full_name != github.repository"
        jobs = re.findall(r"^  ([a-z-]+):\n((?:    .*\n|\n)+)", text, flags=re.M)
        self.assertEqual([name for name, _ in jobs], ["validate", "tests", "inverter-crosscheck", "verify-sources"])
        for name, body in jobs[:3]:
            self.assertIn(condition, body, name)


if __name__ == "__main__":
    unittest.main()
