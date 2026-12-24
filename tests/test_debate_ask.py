"""skills/debate/scripts/ask.sh: prompt never reaches a shell, Codex stays read-only,
Gemini falls back only on busy/quota errors. Uses fake codex and curl; no network.
Run: python3 -m unittest discover -s tests"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "debate" / "scripts" / "ask.sh"

# Fake codex: records its argv and stdin, writes the answer to --output-last-message.
FAKE_CODEX = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
stdin = sys.stdin.read()
json.dump({"args": args, "stdin": stdin}, open(os.environ["FAKE_LOG"], "w"))
if os.environ.get("FAKE_CODEX_FAIL"):
    sys.exit(1)
out = args[args.index("--output-last-message") + 1]
open(out, "w").write("codex says hi")
'''

# Fake curl: reads the JSON body from stdin and answers per model from FAKE_GEMINI (model -> response).
FAKE_CURL = r'''#!/usr/bin/env python3
import json, os, sys
body = json.loads(sys.stdin.read())
calls = os.environ["FAKE_LOG"]
seen = json.load(open(calls)) if os.path.exists(calls) else []
seen.append({"args": sys.argv[1:], "body": body})
json.dump(seen, open(calls, "w"))
answers = json.loads(os.environ["FAKE_GEMINI"])
print(json.dumps(answers[body["model"]]))
'''

OK = {"choices": [{"message": {"content": "gemini says hi"}}]}


def err(code):
    return [{"error": {"code": code, "message": "fake %d" % code}}]


INJECTION = 'topic $(touch {p}/pwned1) `touch {p}/pwned2` "; touch {p}/pwned3; echo "'


class AskTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        bindir = self.tmp / "bin"
        bindir.mkdir()
        for name, src in (("codex", FAKE_CODEX), ("curl", FAKE_CURL)):
            path = bindir / name
            path.write_text(src)
            path.chmod(0o755)
        self.log = self.tmp / "log.json"
        self.prompt = self.tmp / "prompt.txt"
        self.prompt.write_text(INJECTION.format(p=self.tmp))
        self.env = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}", FAKE_LOG=str(self.log))

    def run_ask(self, *args, **env):
        return subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True,
                              env=dict(self.env, **env), cwd=self.tmp, timeout=60)

    def assert_not_injected(self):
        for n in (1, 2, 3):
            self.assertFalse((self.tmp / f"pwned{n}").exists(), f"pwned{n} created")

    def test_codex_reads_prompt_from_stdin_read_only(self):
        r = self.run_ask("codex", str(self.prompt))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "codex says hi")
        call = json.loads(self.log.read_text())
        self.assertEqual(call["stdin"], self.prompt.read_text())
        self.assertIn("read-only", call["args"])
        self.assertEqual(call["args"][-1], "-")
        for banned in ("--full-auto", "--dangerously-bypass-approvals-and-sandbox"):
            self.assertNotIn(banned, call["args"])
        self.assertFalse(any("topic" in a for a in call["args"]), "prompt leaked into argv")
        self.assert_not_injected()

    def test_codex_failure_exits_1(self):
        r = self.run_ask("codex", str(self.prompt), FAKE_CODEX_FAIL="1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("codex call failed", r.stderr)

    def test_gemini_sends_prompt_in_json_body(self):
        r = self.run_ask("gemini", str(self.prompt), DEBATE_GEMINI_MODELS="m1",
                         FAKE_GEMINI=json.dumps({"m1": OK}))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "gemini says hi")
        self.assertIn("[gemini model: m1]", r.stderr)
        call = json.loads(self.log.read_text())[0]
        self.assertEqual(call["body"]["messages"][0]["content"], self.prompt.read_text())
        self.assertFalse(any("topic" in a for a in call["args"]), "prompt leaked into argv")
        self.assert_not_injected()

    def test_gemini_falls_back_on_busy_and_quota(self):
        answers = {"m1": err(503), "m2": err(429), "m3": OK}
        r = self.run_ask("gemini", str(self.prompt), DEBATE_GEMINI_MODELS="m1 m2 m3",
                         FAKE_GEMINI=json.dumps(answers))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("[gemini model: m3]", r.stderr)
        self.assertEqual([c["body"]["model"] for c in json.loads(self.log.read_text())],
                         ["m1", "m2", "m3"])

    def test_gemini_stops_on_other_errors(self):
        answers = {"m1": err(404), "m2": OK}
        r = self.run_ask("gemini", str(self.prompt), DEBATE_GEMINI_MODELS="m1 m2",
                         FAKE_GEMINI=json.dumps(answers))
        self.assertEqual(r.returncode, 1)
        self.assertIn("m1 error 404", r.stderr)
        self.assertEqual(len(json.loads(self.log.read_text())), 1)

    def test_gemini_all_busy_exits_1(self):
        answers = {"m1": err(503), "m2": err(503)}
        r = self.run_ask("gemini", str(self.prompt), DEBATE_GEMINI_MODELS="m1 m2",
                         FAKE_GEMINI=json.dumps(answers))
        self.assertEqual(r.returncode, 1)
        self.assertIn("all gemini models busy", r.stderr)

    def test_usage_errors_exit_2(self):
        empty = self.tmp / "empty.txt"
        empty.write_text("")
        for args in ((), ("codex",), ("foo", str(self.prompt)), ("codex", str(empty)),
                     ("gemini", str(self.tmp / "missing.txt"))):
            with self.subTest(args=args):
                self.assertEqual(self.run_ask(*args).returncode, 2)


if __name__ == "__main__":
    unittest.main()
