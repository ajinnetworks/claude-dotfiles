"""omniroute/omniroute-mcp.sh: leaderboard sync off, --provision stops before MCP. Run: python3 -m unittest discover -s tests"""
import os
import pathlib
import subprocess
import tempfile
import unittest

WRAPPER = pathlib.Path(__file__).resolve().parent.parent / "omniroute" / "omniroute-mcp.sh"
UNUSED_PORT = "1"


class OmnirouteMcpTest(unittest.TestCase):
    def run_wrapper(self, *args: str, key: str = '{"key":"k"}') -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / "bin").mkdir()
            (home / "data").mkdir()
            (home / "data" / "admin-password").write_text("x", encoding="utf-8")
            if key:
                (home / "data" / "mcp-key.json").write_text(key, encoding="utf-8")
            # The gateway health check succeeds; every other request fails
            fakes = {
                "omniroute": 'echo "$1 sync=$ARENA_ELO_SYNC_ENABLED"',
                "omniroute-reset-password": "exit 0",
                "sleep": "exit 0",
                "curl": 'case "$*" in */api/monitoring/health) exit 0;; *) exit 22;; esac',
            }
            for name, body in fakes.items():
                (home / "bin" / name).write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8")
                (home / "bin" / name).chmod(0o755)
            env = {**os.environ, "HOME": tmp, "DATA_DIR": f"{tmp}/data", "OMNI_PORT": UNUSED_PORT, "PATH": f"{tmp}/bin:{os.environ['PATH']}"}
            return subprocess.run(["bash", str(WRAPPER), *args], env=env, capture_output=True, text=True, timeout=60)

    def test_starts_mcp_with_the_leaderboard_sync_off(self):
        result = self.run_wrapper()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "--mcp sync=false")

    def test_provision_does_not_start_mcp(self):
        result = self.run_wrapper("--provision")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_provision_fails_when_no_key_was_created(self):
        self.assertNotEqual(self.run_wrapper("--provision", key="").returncode, 0)


if __name__ == "__main__":
    unittest.main()
