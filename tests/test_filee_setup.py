"""setup/filee.sh must fail, and install nothing, when the download is bad. Run: python3 -m unittest discover -s tests"""
import os
import pathlib
import platform
import subprocess
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "setup" / "filee.sh"
WRITE_BAD_FILE = 'while [ "$1" != -o ]; do shift; done; echo tampered >"$2"'


@unittest.skipUnless(platform.machine() == "x86_64", "the script supports x86_64 only")
class FileeSetupTest(unittest.TestCase):
    def run_with_fake_curl(self, body: str) -> tuple[subprocess.CompletedProcess, bool]:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            curl = home / "bin" / "curl"
            curl.parent.mkdir()
            curl.write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8")
            curl.chmod(0o755)
            env = {"HOME": tmp, "LOG": f"{tmp}/log", "PATH": f"{curl.parent}:{os.environ['PATH']}"}
            result = subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True, timeout=30)
            return result, (home / ".local").exists()

    def test_fails_when_download_fails(self):
        result, installed = self.run_with_fake_curl("exit 22")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("download failed", result.stderr)
        self.assertFalse(installed)

    def test_rejects_a_file_with_the_wrong_checksum(self):
        result, installed = self.run_with_fake_curl(WRITE_BAD_FILE)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("checksum mismatch", result.stderr)
        self.assertFalse(installed)


if __name__ == "__main__":
    unittest.main()
