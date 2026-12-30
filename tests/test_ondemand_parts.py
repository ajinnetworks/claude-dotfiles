"""Every on-demand part named in install.sh has an executable setup script. Run: python3 -m unittest discover -s tests"""
import os
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def ondemand_parts() -> list[str]:
    text = (ROOT / "install.sh").read_text(encoding="utf-8")
    match = re.search(r'^ONDEMAND_PARTS="([^"]*)"', text, flags=re.M)
    if match is None:
        raise AssertionError("ONDEMAND_PARTS not found in install.sh")
    return match.group(1).split()


class OndemandPartsTest(unittest.TestCase):
    def test_parts_list_is_not_empty(self):
        self.assertTrue(ondemand_parts())

    def test_each_part_has_an_executable_setup_script(self):
        for part in ondemand_parts():
            with self.subTest(part=part):
                script = ROOT / "setup" / f"{part}.sh"
                self.assertTrue(script.is_file(), f"missing {script}")
                self.assertTrue(os.access(script, os.X_OK), f"not executable: {script}")

    def test_each_part_requires_log(self):
        for part in ondemand_parts():
            with self.subTest(part=part):
                text = (ROOT / "setup" / f"{part}.sh").read_text(encoding="utf-8")
                self.assertRegex(text, r'\$\{LOG:\?\}', f"{part}.sh must fail fast without LOG")

    def test_moved_parts_are_on_demand(self):
        for part in ("openmontage", "remcp", "ytshorts", "filee", "craft-anything"):
            with self.subTest(part=part):
                self.assertIn(part, ondemand_parts())


if __name__ == "__main__":
    unittest.main()
