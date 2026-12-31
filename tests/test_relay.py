"""Exercise the real CLI in a disposable worktree, including under Git hooks."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

RELAY = Path(__file__).resolve().parents[1] / "src" / "relay.py"


class RelayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(HOME=tmp.name, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "-q")
        self.source = self.repo / "fare.py"
        self.source.write_text("free_at = 50\n")
        self.git("add", "fare.py")
        self.commit()

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=True)

    def commit(self):
        self.git("-c", "user.name=Demo", "-c", "user.email=demo@example.invalid",
                 "-c", "core.hooksPath=/dev/null", "commit", "-q", "--allow-empty", "-m", "demo")

    def relay(self, status, *args):
        result = subprocess.run([sys.executable, str(RELAY), *args], cwd=self.repo,
                                env=self.env, text=True, capture_output=True)
        code = ["PASS", "FAIL", "STALE", "UNVERIFIED", "ERROR"].index(status)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code != 4:
            self.assertEqual(result.stdout.splitlines()[0], "# Relay · " + status)
        return result.stdout

    def save(self, status="PASS", cmd="pass", path="fare.py"):
        run = ["--run", sys.executable, "-c", cmd] if cmd else []
        return self.relay(status, "save", path, "--goal", "Free shipping at $50",
                          "--tried", "Changed the threshold", "--next", "Test $49", *run)

    def test_unverified(self):
        self.save("UNVERIFIED", None)
        self.relay("UNVERIFIED", "resume")

    def test_failure(self):
        self.save("FAIL", "raise SystemExit(7)")
        self.assertIn("exit 7", self.relay("FAIL", "resume"))

    def test_same_commit(self):
        self.save(cmd="from fare import free_at; assert free_at == 50")
        for amount in (51, 52):
            self.source.write_text("free_at = %s\n" % amount)
            self.assertIn("Changed since save: fare.py", self.relay("STALE", "resume"))

    def test_deleted(self):
        self.save()
        self.source.unlink()
        self.relay("STALE", "resume")

    def test_commit(self):
        self.save()
        self.commit()
        self.assertIn("Changed since save: HEAD", self.relay("STALE", "resume"))

    def test_read_only(self):
        self.save(cmd="with open('count', 'a') as f: f.write('x')")
        for phrase in ["Free shipping", "Changed the threshold", "Test $49"]:
            self.assertIn(phrase, self.relay("PASS", "resume"))
        self.assertEqual((self.repo / "count").read_text(), "x")

    def test_modified_during_check(self):
        self.save("STALE", "open('fare.py', 'w').close()")
        self.source.write_text("free_at = 50\n")
        self.relay("STALE", "resume")

    def test_bad_paths(self):
        (self.repo / "link").symlink_to("fare.py")
        for path in ["../outside", "link", ".git/config"]:
            self.save("ERROR", path=path)

    def test_incomplete_note_never_prints_pass(self):
        self.save()
        path = self.repo / ".git/relay.json"
        note = json.loads(path.read_bytes())
        for field in ("goal", "tried", "next", "unstable", "code"):
            broken = note.copy()
            del broken[field]
            path.write_text(json.dumps(broken))
            self.assertEqual(self.relay("ERROR", "resume"), "")

    def test_no_record(self):
        self.relay("ERROR", "resume")

    def test_multiple_files(self):
        (self.repo / "test case").write_text("sample")
        self.relay("PASS", "save", "fare.py", "test case", "--goal", "g", "--tried", "t",
                   "--next", "n", "--run", sys.executable, "-c", "pass")
        (self.repo / "test case").write_text("updated")
        self.assertIn("Changed since save: test case", self.relay("STALE", "resume"))


if __name__ == "__main__":
    unittest.main()
