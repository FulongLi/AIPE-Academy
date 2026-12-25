"""The figures of the Buck design tutorial that this repository draws are what the script draws, every figure the
tutorial shows has a narrow edition, each drawn file is a static, accessible vector image of its edition, and the
migration record holds the hash of every migrated file as it is now."""
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest
import xml.dom.minidom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_buck_figures as figures  # noqa: E402
import figure_style as lib  # noqa: E402

LESSON = ROOT / "curriculum/03-converters/buck-converter.md"


class BuckFigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        for relative, content in figures.build().items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run scripts/build_buck_figures.py")

    def test_every_figure_of_the_tutorial_has_a_narrow_edition(self):
        shown = re.findall(r"!\[[^\]]*\]\(([^)]+\.svg)\)", LESSON.read_text(encoding="utf-8"))
        self.assertEqual(len(shown), 3)
        for target in shown:
            wide = (LESSON.parent / target).resolve()
            self.assertTrue(wide.is_file(), target)
            self.assertTrue(wide.with_suffix(".narrow.svg").is_file(), f"{target} has no narrow edition")

    def test_the_migration_record_holds_the_files_as_they_are(self):
        record = json.loads((ROOT / "references/website-migration.json").read_text(encoding="utf-8"))
        assets = record["entries"][0]["assets"]
        for asset in assets:
            content = (ROOT / asset["destination"]).read_text(encoding="utf-8").replace("\r\n", "\n")
            self.assertEqual(hashlib.sha256(content.encode("utf-8")).hexdigest(), asset["sha256"], asset["destination"])
        redrawn = {Path(a["destination"]).name for a in assets if "redrawn" in a}
        self.assertEqual(redrawn, {f"{name}.svg" for name in figures.WIDE_TOO})
        for asset in assets:
            if "redrawn" in asset:
                self.assertNotEqual(asset["migrated_sha256"], asset["sha256"])

    def test_drawn_files_are_static_accessible_and_sized_for_their_edition(self):
        for relative in figures.build():
            text = (ROOT / relative).read_text(encoding="utf-8")
            root = xml.dom.minidom.parseString(text).documentElement
            edition = "narrow" if relative.endswith(".narrow.svg") else "wide"
            self.assertEqual(root.getAttribute("width"), f"{lib.EDITIONS[edition]['display']:.0f}", relative)
            self.assertEqual(root.getAttribute("viewBox").split()[2], f"{lib.WIDTH:.0f}", relative)
            self.assertTrue(root.getElementsByTagName("title") and root.getElementsByTagName("desc"), relative)
            for forbidden in ("<script", "<foreignObject", "href=", "<image", "@import", "url("):
                self.assertNotIn(forbidden, text, f"{relative} contains {forbidden}")


if __name__ == "__main__":
    unittest.main()
