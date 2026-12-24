"""The narrow editions of the three figures of the Buck design tutorial are what the script draws, every figure the
tutorial shows has one, and each is a static, accessible vector image sized for a phone."""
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

    def test_narrow_editions_are_static_accessible_and_sized_for_a_phone(self):
        for relative in figures.build():
            text = (ROOT / relative).read_text(encoding="utf-8")
            root = xml.dom.minidom.parseString(text).documentElement
            self.assertEqual(root.getAttribute("width"), f"{lib.EDITIONS['narrow']['display']:.0f}", relative)
            self.assertEqual(root.getAttribute("viewBox").split()[2], f"{lib.WIDTH:.0f}", relative)
            self.assertTrue(root.getElementsByTagName("title") and root.getElementsByTagName("desc"), relative)
            for forbidden in ("<script", "<foreignObject", "href=", "<image", "@import", "url("):
                self.assertNotIn(forbidden, text, f"{relative} contains {forbidden}")


if __name__ == "__main__":
    unittest.main()
