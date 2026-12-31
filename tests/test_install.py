"""Exercise installation in disposable Git repositories."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


INSTALL = Path(__file__).resolve().parents[1] / "scripts" / "install"
SLOTS = (Path(".agents/skills/relay"), Path(".claude/skills/relay"))


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.repo = self.base / "project with spaces"
        self.repo.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(HOME=tmp.name, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "-q")
        (self.repo / "source.py").write_text("value = 1\n")
        self.git("add", "source.py")
        self.git("-c", "user.name=Demo", "-c", "user.email=demo@example.invalid",
                 "-c", "core.hooksPath=/dev/null", "commit", "-qm", "initial")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def install(self, target=None, uninstall=False, succeeds=True):
        args = [sys.executable, str(INSTALL), str(target or self.repo)]
        if uninstall:
            args.append("--uninstall")
        result = subprocess.run(args, cwd=self.base, env=self.env, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if succeeds:
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0, result.stderr + result.stdout)
        return result

    def relay(self, slot, *args, expected=0):
        result = subprocess.run([sys.executable, str(self.repo / slot / "scripts/relay.py"),
                                 *args], cwd=self.repo, env=self.env, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(result.returncode, expected, result.stderr + result.stdout)
        return result.stdout

    def test_install_reinstall_and_shared_handoff(self):
        self.install()
        originals = {}
        for slot in SLOTS:
            for path in (slot / "SKILL.md", slot / "scripts/relay.py"):
                originals[path] = (self.repo / path).read_bytes()
        self.install()
        for path, contents in originals.items():
            self.assertEqual((self.repo / path).read_bytes(), contents)
        for writer, reader in (SLOTS, SLOTS[::-1]):
            self.relay(writer, "save", "source.py", "--goal", "goal", "--tried", "tried",
                       "--next", "next", "--run", sys.executable, "-c", "pass")
            self.assertIn("# Relay · PASS", self.relay(reader, "resume"))
            source = self.repo / "source.py"
            source.write_text(source.read_text() + "# changed\n")
            self.assertIn("# Relay · STALE", self.relay(reader, "resume", expected=2))

    def test_uninstall_preserves_handoff_and_other_files(self):
        self.install()
        self.relay(SLOTS[0], "save", "source.py", "--goal", "g", "--tried", "t",
                   "--next", "n", expected=3)
        note = self.repo / ".git/relay.json"
        before = note.read_bytes()
        other = self.repo / ".agents/skills/other/SKILL.md"
        other.parent.mkdir(parents=True)
        other.write_text("keep")
        self.install(uninstall=True)
        self.assertEqual(note.read_bytes(), before)
        self.assertEqual(other.read_text(), "keep")
        for slot in SLOTS:
            self.assertFalse((self.repo / slot / "SKILL.md").exists())
            self.assertFalse((self.repo / slot / "scripts/relay.py").exists())

    def test_conflict_does_not_write_either_slot(self):
        conflict = self.repo / SLOTS[1] / "SKILL.md"
        conflict.parent.mkdir(parents=True)
        conflict.write_text("existing user content")
        self.install(succeeds=False)
        self.assertEqual(conflict.read_text(), "existing user content")
        self.assertFalse((self.repo / SLOTS[0]).exists())
        self.assertFalse((self.repo / SLOTS[1] / "scripts/relay.py").exists())

    def test_modified_files_refuse_uninstall_without_partial_removal(self):
        self.install()
        modified = self.repo / SLOTS[1] / "SKILL.md"
        modified.write_text("user changes")
        self.install(uninstall=True, succeeds=False)
        self.assertEqual(modified.read_text(), "user changes")
        for slot in SLOTS:
            self.assertTrue((self.repo / slot / "SKILL.md").is_file())
            self.assertTrue((self.repo / slot / "scripts/relay.py").is_file())

    def test_parent_symlink_outside_repo_is_rejected(self):
        outside = self.base / "outside"
        outside.mkdir()
        (self.repo / ".agents").symlink_to(outside, target_is_directory=True)
        self.install(succeeds=False)
        self.assertEqual(list(outside.iterdir()), [])
        self.assertFalse((self.repo / SLOTS[1]).exists())

    def test_rejects_non_repo_and_subdirectory(self):
        nonrepo = self.base / "not a repo"
        nonrepo.mkdir()
        subdir = self.repo / "nested"
        subdir.mkdir()
        for target in (nonrepo, subdir):
            with self.subTest(target=target):
                self.install(target, succeeds=False)
                for slot in SLOTS:
                    self.assertFalse((target / slot).exists())


if __name__ == "__main__":
    unittest.main()
