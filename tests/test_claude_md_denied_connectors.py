"""claude/CLAUDE.md must list every connector that setup/deny-connectors.py denies."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "setup" / "deny-connectors.py"
CLAUDE_MD = ROOT / "claude" / "CLAUDE.md"


def denied_names():
    text = SCRIPT.read_text(encoding="utf-8")
    block = re.search(r"CONNECTORS = \((.*?)\)", text, re.S)
    if block is None:
        raise AssertionError("CONNECTORS tuple not found")
    return re.findall(r'"([^"]+)"', block.group(1))


class ClaudeMdDeniedConnectorsTest(unittest.TestCase):
    def test_it_should_list_every_denied_connector(self):
        doc = CLAUDE_MD.read_text(encoding="utf-8")
        names = denied_names()
        self.assertTrue(names)
        missing = [n for n in names if f"`{n}`" not in doc]
        self.assertEqual(missing, [], "add these to the denied-connector line in claude/CLAUDE.md")

    def test_it_should_point_at_the_script(self):
        self.assertIn("setup/deny-connectors.py", CLAUDE_MD.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
