import contextlib
import io
import os
import tempfile
import unittest

from _load import load, read


class PointerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = self.tmp.name
        self.hermes_home = os.path.join(self.home, "hermes-home")
        os.makedirs(self.hermes_home, exist_ok=True)
        self.saved = {k: os.environ.get(k) for k in ("HOME", "HERMES_HOME", "POSTMORTEM_THIS_HOME")}
        os.environ["HOME"] = self.home
        os.environ["HERMES_HOME"] = self.hermes_home
        os.environ["POSTMORTEM_THIS_HOME"] = os.path.join(self.home, "config")
        self.mod = load("install_pointer")
        self.index = os.path.join(self.home, "vault", "postmortem-this", "index.md")

    def tearDown(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self.tmp.cleanup()

    def cli(self, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = self.mod.main(list(args))
        return code, buf.getvalue()

    def test_preview_changes_nothing(self):
        code, out = self.cli("--harness", "hermes", "--index", self.index)
        self.assertEqual(code, 2, out)
        self.assertIn("consent required", out)
        self.assertIn(self.index, out)
        self.assertIn("at most once per task", out)
        self.assertFalse(os.path.exists(os.path.join(self.hermes_home, "SOUL.md")))

    def test_yes_writes_hermes_soul(self):
        code, out = self.cli("--harness", "hermes", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        path = os.path.join(self.hermes_home, "SOUL.md")
        body = read(path)
        self.assertIn("## postmortem-this", body)
        self.assertIn(f"read the postmortem-this index at {self.index}", body)
        self.assertIn("at most once per task", body)
        self.assertIn("only if the user says yes", body)
        code, out = self.cli("--harness", "hermes", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("already present", out)
        self.assertEqual(read(path), body)

    def test_harness_targets_live_under_home(self):
        for harness in ("claude", "codex", "opencode", "agents"):
            code, out = self.cli("--harness", harness, "--index", self.index, "--yes")
            self.assertEqual(code, 0, f"{harness}: {out}")
        expected = {
            "claude": os.path.join(self.home, ".claude", "CLAUDE.md"),
            "codex": os.path.join(self.home, ".codex", "AGENTS.md"),
            "opencode": os.path.join(self.home, ".config", "opencode", "AGENTS.md"),
            "agents": os.path.join(self.home, "AGENTS.md"),
        }
        for path in expected.values():
            self.assertIn("## postmortem-this", read(path))

    def test_dutch_pointer_text(self):
        code, out = self.cli("--harness", "claude", "--index", self.index, "--language", "nl", "--yes")
        self.assertEqual(code, 0, out)
        body = read(os.path.join(self.home, ".claude", "CLAUDE.md"))
        self.assertIn("Lees voordat je aan een nieuw project of een grote taak begint", body)
        self.assertIn("hooguit een keer per taak", body)
        self.assertIn(self.index, body)

    def test_existing_file_is_kept(self):
        path = os.path.join(self.home, "AGENTS.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write("# Rules\n\nKeep this line.\n")
        code, out = self.cli("--file", path, "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        body = read(path)
        self.assertTrue(body.startswith("# Rules\n\nKeep this line.\n"))
        self.assertEqual(body.count("## postmortem-this"), 1)

    def test_old_v01_pointer_is_replaced_and_next_section_kept(self):
        path = os.path.join(self.home, "AGENTS.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(
                "# Rules\n\n## postmortem-this\n\nBefore planning work in this repo, read "
                "`.postmortem-this/lessons.md` if it exists and apply the rules that match the "
                "task. When a substantial task is finished, offer once in the session to run a "
                "postmortem (`postmortem-this`), and run it only if the user says yes.\n\n"
                "## Other rules\n\nKeep me.\n"
            )
        code, out = self.cli("--file", path, "--index", self.index)
        self.assertEqual(code, 2, out)
        self.assertIn("older postmortem-this pointer", out)
        self.assertNotIn("added the pointer", out)
        self.assertIn(".postmortem-this/lessons.md", read(path))
        code, out = self.cli("--file", path, "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        body = read(path)
        self.assertIn(self.index, body)
        self.assertNotIn(".postmortem-this/lessons.md", body)
        self.assertNotIn("offer once in the session", body)
        self.assertIn("## Other rules\n\nKeep me.", body)
        self.assertEqual(body.count("## postmortem-this"), 1)

    def test_project_dir_mode(self):
        project = os.path.join(self.home, "proj")
        os.makedirs(project)
        code, out = self.cli("--dir", project, "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("## postmortem-this", read(os.path.join(project, "AGENTS.md")))

    def test_no_config_no_index_is_an_error(self):
        code, out = self.cli("--harness", "claude")
        self.assertEqual(code, 7, out)
        self.assertIn("no wiki configured", out)
        self.assertFalse(os.path.exists(os.path.join(self.home, ".claude", "CLAUDE.md")))

    def test_unreadable_target_is_not_overwritten(self):
        path = os.path.join(self.home, "AGENTS.md")
        open(path, "w").close()
        code, out = self.cli("--file", path, "--index", self.index, "--yes")
        self.assertEqual(code, 7, out)
        self.assertIn("empty (0 bytes)", out)
        self.assertEqual(os.path.getsize(path), 0)

    @unittest.skipIf(os.name != "posix" or os.geteuid() == 0, "needs a non-root POSIX user")
    def test_readonly_target_folder_is_not_changed(self):
        ro = os.path.join(self.home, "ro")
        os.makedirs(ro)
        os.chmod(ro, 0o555)
        try:
            code, out = self.cli("--file", os.path.join(ro, "AGENTS.md"), "--index", self.index, "--yes")
            self.assertEqual(code, 7, out)
            self.assertIn("nothing was changed", out)
            self.assertNotIn("Traceback", out)
            self.assertEqual(os.listdir(ro), [])
        finally:
            os.chmod(ro, 0o755)
        code, out = self.cli("--file", os.path.join(ro, "AGENTS.md"), "--index", self.index)
        self.assertEqual(code, 2, out)
        self.assertIn("consent required", out)


if __name__ == "__main__":
    unittest.main()
