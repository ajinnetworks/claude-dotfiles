"""Tests for setup/codex-default-model.py. Run: python3 -m unittest discover -s tests"""
import pathlib
import subprocess
import sys
import tempfile
import tomllib
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "setup" / "codex-default-model.py"
MODEL = "gpt-5.4-mini"
OLD_APPEND_LINE = f"grep -qs '^model *=' \"$F\" || echo 'model = \"{MODEL}\"' >> \"$F\""


def run(config: pathlib.Path, model: str = MODEL) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), model, str(config)],
                          capture_output=True, text=True, check=False)


def root_model(config: pathlib.Path):
    return tomllib.loads(config.read_text(encoding="utf-8")).get("model")


class CodexDefaultModelTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.config = pathlib.Path(self.tmp.name) / ".codex" / "config.toml"

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, text: str):
        self.config.parent.mkdir(parents=True, exist_ok=True)
        self.config.write_text(text, encoding="utf-8")

    def test_it_should_reproduce_the_old_append_bug(self):
        """Regression proof: the previous one-liner leaves the root model unset."""
        self.write('[projects."/workspace/example"]\ntrust_level = "trusted"\n')
        subprocess.run(["bash", "-c", OLD_APPEND_LINE], env={"F": str(self.config)}, check=True)
        self.assertIsNone(root_model(self.config))

    def test_it_should_set_root_model_when_a_table_already_exists(self):
        self.write('[projects."/workspace/example"]\ntrust_level = "trusted"\n')
        self.assertEqual(run(self.config).returncode, 0)
        data = tomllib.loads(self.config.read_text(encoding="utf-8"))
        self.assertEqual(data["model"], MODEL)
        self.assertEqual(data["projects"]["/workspace/example"], {"trust_level": "trusted"})

    def test_it_should_create_the_file_when_missing(self):
        self.assertEqual(run(self.config).returncode, 0)
        self.assertEqual(root_model(self.config), MODEL)

    def test_it_should_handle_an_empty_file(self):
        self.write("")
        self.assertEqual(run(self.config).returncode, 0)
        self.assertEqual(root_model(self.config), MODEL)

    def test_it_should_keep_an_existing_root_model(self):
        original = 'model = "other-model"\n[profiles.x]\nmodel = "y"\n'
        self.write(original)
        self.assertEqual(run(self.config).returncode, 0)
        self.assertEqual(self.config.read_text(encoding="utf-8"), original)

    def test_it_should_not_treat_a_table_model_as_root(self):
        self.write('[profiles.fast]\nmodel = "tiny"\n')
        self.assertEqual(run(self.config).returncode, 0)
        data = tomllib.loads(self.config.read_text(encoding="utf-8"))
        self.assertEqual(data["model"], MODEL)
        self.assertEqual(data["profiles"]["fast"]["model"], "tiny")

    def test_it_should_be_idempotent(self):
        run(self.config)
        first = self.config.read_text(encoding="utf-8")
        run(self.config)
        self.assertEqual(self.config.read_text(encoding="utf-8"), first)

    def test_it_should_leave_invalid_toml_untouched(self):
        broken = "model = \n[[["
        self.write(broken)
        result = run(self.config)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.config.read_text(encoding="utf-8"), broken)

    def test_it_should_reject_missing_arguments(self):
        result = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1)


if __name__ == "__main__":
    unittest.main()
