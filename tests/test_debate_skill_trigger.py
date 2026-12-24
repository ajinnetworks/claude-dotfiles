"""The debate skill's description must only trigger on explicit multi-model requests."""
import pathlib
import re
import unittest

SKILL = pathlib.Path(__file__).resolve().parent.parent / "skills" / "debate" / "SKILL.md"
BROAD_TRIGGERS = ("pros and cons", "장단점", "tradeoff")


def read_description():
    text = SKILL.read_text(encoding="utf-8")
    front = text.split("---", 2)[1]
    match = re.search(r"description: >-\n((?:  .*\n)+)", front)
    if match is None:
        raise AssertionError("description block not found in front matter")
    return " ".join(line.strip() for line in match.group(1).splitlines())


class DebateTriggerTest(unittest.TestCase):
    def test_it_should_name_only_explicit_multi_model_triggers(self):
        desc = read_description()
        use_part = desc.split("Do not use", 1)[0]
        for phrase in ("3자 토론", "multi-model debate", "/debate"):
            self.assertIn(phrase, use_part)
        for phrase in BROAD_TRIGGERS:
            self.assertNotIn(phrase, use_part.lower())

    def test_it_should_exclude_broad_wording_and_bare_debate(self):
        desc = read_description()
        self.assertIn("Do not use", desc)
        excluded = desc.split("Do not use", 1)[1].lower()
        for phrase in BROAD_TRIGGERS + ("agent-debate",):
            self.assertIn(phrase, excluded)

    def test_it_should_disclose_external_transfer(self):
        self.assertIn("OpenAI and Google", read_description())


if __name__ == "__main__":
    unittest.main()
