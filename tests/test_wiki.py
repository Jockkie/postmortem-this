import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest

from _load import ROOT, SCRIPTS, load, read

GOOD_REPORT = """## 1. Goal and outcome

De taak is af.

## 2. What I did

- Draaide de test [bewijs: unittest]

## 3. What worked

- De test eerst draaien.

## 4. Where it went wrong and why

Er ging niets mis.

## 5. How I learned

De foutuitvoer.

## 6. Next time

Geen
"""


class WikiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = self.tmp.name
        self.saved = {k: os.environ.get(k) for k in ("HOME", "POSTMORTEM_THIS_HOME", "POSTMORTEM_THIS_CONFIG")}
        os.environ["HOME"] = self.home
        os.environ["POSTMORTEM_THIS_HOME"] = os.path.join(self.home, "config")
        os.environ.pop("POSTMORTEM_THIS_CONFIG", None)
        self.mod = load("wiki")
        self.lessons_mod = load("lessons")
        self.wiki = os.path.join(self.home, "Vault", "postmortem-this")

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

    def test_candidates_find_obsidian_vault_and_notes_folder(self):
        vault = os.path.join(self.home, "Notes", "Mijn Vault")
        os.makedirs(os.path.join(vault, ".obsidian"))
        folder = os.path.join(self.home, "Documents", "Klad")
        os.makedirs(folder)
        with open(os.path.join(folder, "notitie.md"), "w", encoding="utf-8") as f:
            f.write("# notitie\n")
        found = self.mod.find_candidates(self.home)
        paths = {p for p, _ in found}
        self.assertIn(vault, paths)
        self.assertIn(folder, paths)
        code, out = self.cli("candidates")
        self.assertEqual(code, 0, out)
        self.assertIn("candidate", out)

    def test_candidates_without_any_vault(self):
        code, out = self.cli("candidates")
        self.assertEqual(code, 0, out)
        self.assertIn("no existing vault", out)

    def test_init_preview_changes_nothing(self):
        code, out = self.cli("init", "--path", self.wiki, "--language", "nl")
        self.assertEqual(code, 2, out)
        self.assertIn("Nothing was changed", out)
        self.assertIn(self.wiki, out)
        self.assertFalse(os.path.exists(self.wiki))
        self.assertFalse(os.path.exists(os.path.join(self.home, "config", "config.json")))

    def test_init_in_existing_vault_creates_subfolder_and_config(self):
        vault = os.path.join(self.home, "Vault")
        os.makedirs(os.path.join(vault, ".obsidian"))
        code, out = self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.exists(os.path.join(self.wiki, "index.md")))
        self.assertTrue(os.path.exists(os.path.join(self.wiki, "lessons.md")))
        self.assertTrue(os.path.isdir(os.path.join(self.wiki, "reports")))
        index = read(os.path.join(self.wiki, "index.md"))
        self.assertIn("Lees deze index eerst", index)
        self.assertIn("nog geen actieve lessen", index)
        self.assertTrue(read(os.path.join(self.wiki, "lessons.md")).startswith("# Lessen"))
        config = read(os.path.join(self.home, "config", "config.json"))
        self.assertIn(self.wiki, config)
        self.assertIn('"nl"', config)
        # a second init on the same path is idempotent
        code, out = self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        self.assertEqual(code, 0, out)
        self.assertEqual(read(os.path.join(self.wiki, "index.md")), index)

    def test_init_without_wiki_proposes_plain_markdown_and_nothing_else(self):
        code, out = self.cli("init", "--path", self.wiki, "--language", "en", "--yes")
        self.assertEqual(code, 0, out)
        self.assertEqual(
            sorted(os.listdir(self.wiki)),
            ["index.md", "lessons.md", "reports"],
        )

    def test_init_refuses_foreign_index(self):
        os.makedirs(self.wiki)
        foreign = os.path.join(self.wiki, "index.md")
        with open(foreign, "w", encoding="utf-8") as f:
            f.write("# My own index\n\nDo not touch.\n")
        code, out = self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        self.assertEqual(code, 7, out)
        self.assertIn("not written by postmortem-this", out)
        self.assertEqual(read(foreign), "# My own index\n\nDo not touch.\n")
        self.assertFalse(os.path.exists(os.path.join(self.wiki, "lessons.md")))

    def test_init_refuses_a_second_location_without_replace(self):
        other = os.path.join(self.home, "other-wiki")
        self.assertEqual(self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")[0], 0)
        code, out = self.cli("init", "--path", other, "--language", "nl", "--yes")
        self.assertEqual(code, 2, out)
        self.assertIn("already configured", out)
        self.assertFalse(os.path.exists(other))
        code, out = self.cli("init", "--path", other, "--language", "nl", "--yes", "--replace")
        self.assertEqual(code, 0, out)
        self.assertIn(other, read(os.path.join(self.home, "config", "config.json")))

    def test_init_rejects_unsupported_language(self):
        code, out = self.cli("init", "--path", self.wiki, "--language", "xx", "--yes")
        self.assertEqual(code, 2, out)
        self.assertIn("not supported", out)
        self.assertFalse(os.path.exists(self.wiki))

    def test_init_refuses_zero_byte_index(self):
        os.makedirs(self.wiki)
        index = os.path.join(self.wiki, "index.md")
        open(index, "w").close()
        code, out = self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        self.assertEqual(code, 7, out)
        self.assertIn("0 bytes", out)
        self.assertEqual(os.path.getsize(index), 0)

    def test_init_refuses_icloud_placeholder_index(self):
        os.makedirs(self.wiki)
        with open(os.path.join(self.wiki, ".index.md.icloud"), "w", encoding="utf-8") as f:
            f.write("placeholder")
        code, out = self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        self.assertEqual(code, 7, out)
        self.assertIn("iCloud placeholder", out)
        self.assertFalse(os.path.exists(os.path.join(self.wiki, "index.md")))

    def test_status_before_and_after_init(self):
        code, out = self.cli("status")
        self.assertEqual(code, 7, out)
        self.assertIn("no wiki configured", out)
        self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        code, out = self.cli("status")
        self.assertEqual(code, 0, out)
        self.assertIn(self.wiki, out)
        self.assertIn("language: nl", out)
        self.assertIn("0 active", out)

    def test_report_needs_consent_and_a_clean_check(self):
        self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        report = os.path.join(self.home, "report.md")
        with open(report, "w", encoding="utf-8") as f:
            f.write(GOOD_REPORT)
        code, out = self.cli("report", report)
        self.assertEqual(code, 2, out)
        self.assertIn("Nothing was changed", out)
        self.assertIn("stays only in the project", out)
        self.assertEqual(os.listdir(os.path.join(self.wiki, "reports")), [])

        bad = os.path.join(self.home, "bad.md")
        with open(bad, "w", encoding="utf-8") as f:
            f.write("<placeholder>\n")
        code, out = self.cli("report", bad, "--yes")
        self.assertEqual(code, 2, out)
        self.assertIn("does not pass check_report.py", out)

        code, out = self.cli("report", report, "--yes")
        self.assertEqual(code, 0, out)
        target = os.path.join(self.wiki, "reports", "report.md")
        self.assertEqual(read(target), GOOD_REPORT)
        self.assertIn("[report](reports/report.md)", read(os.path.join(self.wiki, "index.md")))
        code, out = self.cli("report", report, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("already holds this report", out)
        other = os.path.join(self.home, "other.md")
        with open(other, "w", encoding="utf-8") as f:
            f.write(GOOD_REPORT.replace("De taak is af.", "Een andere sessie."))
        code, out = self.cli("report", other, "--name", "report.md", "--yes")
        self.assertEqual(code, 2, out)
        self.assertIn("already exists with other content", out)

    def test_index_lists_only_the_newest_ten_reports_and_points_at_the_folder(self):
        self.cli("init", "--path", self.wiki, "--language", "en", "--yes")
        reports = os.path.join(self.wiki, "reports")
        for n in range(1, 13):
            with open(os.path.join(reports, f"2026-01-{n:02d}-session-{n:02d}.md"), "w", encoding="utf-8") as f:
                f.write("A saved report.\n")
        code, out = self.cli("index")
        self.assertEqual(code, 0, out)
        index = read(os.path.join(self.wiki, "index.md"))
        self.assertIn("[2026-01-12-session-12](reports/2026-01-12-session-12.md)", index)
        self.assertIn("[2026-01-03-session-03](reports/2026-01-03-session-03.md)", index)
        self.assertNotIn("2026-01-01-session-01.md", index)
        self.assertNotIn("2026-01-02-session-02.md", index)
        self.assertIn("Newest 10 of 12 reports", index)
        self.assertIn("reports/", index)
        self.assertEqual(index.count("](reports/"), 10)

    def test_index_rebuild_and_foreign_index_protection(self):
        self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        index = os.path.join(self.wiki, "index.md")
        os.remove(index)
        code, out = self.cli("index")
        self.assertEqual(code, 0, out)
        self.assertIn("postmortem-this wiki", read(index))
        with open(index, "w", encoding="utf-8") as f:
            f.write("# Mijn eigen index\n")
        code, out = self.cli("index")
        self.assertEqual(code, 7, out)
        self.assertEqual(read(index), "# Mijn eigen index\n")

    def make_v01_file(self, folder, lessons_text):
        path = os.path.join(folder, ".postmortem-this", "lessons.md")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(lessons_text)
        return path

    def test_adopt_moves_v01_lessons_and_leaves_a_pointer(self):
        self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        old_dir = os.path.join(self.home, "project-a")
        old_path = self.make_v01_file(
            old_dir,
            "# Lessen\n\n"
            "## L-001 Als een test faalt, dan draai je hem eerst\n"
            "- when: testwerk\n"
            "- evidence: 2026-12-20, project A\n"
            "- date: 2026-12-20\n"
            "- status: active\n\n"
            "## L-002 Als een deploy faalt, dan lees je de log eerst\n"
            "- when: deploywerk\n"
            "- evidence: 2026-12-21, project A\n"
            "- date: 2026-12-21\n"
            "- status: active\n",
        )
        code, out = self.cli("adopt", old_path)
        self.assertEqual(code, 2, out)
        self.assertIn("Nothing was changed", out)
        self.assertIn("will be added", out)
        self.assertIn("## L-001", read(old_path))
        self.assertEqual(read(os.path.join(self.wiki, "lessons.md")).count("## L-"), 0)

        code, out = self.cli("adopt", old_path, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("adopted L-001 as L-001", out)
        self.assertIn("adopted L-002 as L-002", out)
        self.assertIn("flagged", out)
        wiki_text = read(os.path.join(self.wiki, "lessons.md"))
        self.assertTrue(wiki_text.startswith("# Lessen"))
        self.assertIn("## L-001 Als een test faalt, dan draai je hem eerst", wiki_text)
        self.assertIn("- evidence: 2026-12-20, project A", wiki_text)
        self.assertIn("- flag: mentions a client or project name", wiki_text)
        stub = read(old_path)
        self.assertIn("Lessen verplaatst", stub)
        self.assertIn(os.path.join(self.wiki, "index.md"), stub)
        self.assertNotIn("## L-001", stub)
        index = read(os.path.join(self.wiki, "index.md"))
        self.assertIn("Lessen: 2 actief", index)

    def test_adopt_skips_duplicates_and_can_keep_the_old_file(self):
        self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        wiki_lessons = os.path.join(self.wiki, "lessons.md")
        code, out = self.lessons_cli(
            "add", "--rule", "Als een test faalt, dan draai je hem eerst en lees je de fout",
            "--when", "testwerk", "--evidence", "2026-12-24, wiki", "--date", "2026-12-24",
            path=wiki_lessons,
        )
        self.assertEqual(code, 0, out)
        old_dir = os.path.join(self.home, "project-b")
        old_path = self.make_v01_file(
            old_dir,
            "# Lessen\n\n"
            "## L-001 Als een test faalt, dan draai je hem eerst en lees je de fout\n"
            "- when: testwerk\n"
            "- evidence: 2026-12-24, wiki\n"
            "- date: 2026-12-24\n"
            "- status: active\n\n"
            "## L-002 Als een build faalt, dan lees je de compilerfout eerst\n"
            "- when: bouwwerk\n"
            "- evidence: 2026-12-24, project B\n"
            "- date: 2026-12-24\n"
            "- status: active\n",
        )
        before = read(old_path)
        code, out = self.cli("adopt", old_path, "--yes", "--keep-old")
        self.assertEqual(code, 0, out)
        self.assertIn("skipped L-001", out)
        self.assertIn("adopted L-002 as L-002", out)
        self.assertEqual(read(old_path), before)
        self.assertIn("## L-002 Als een build faalt", read(wiki_lessons))

    def v01_text(self, rule, evidence):
        return (
            "# Lessen\n\n"
            f"## L-001 {rule}\n"
            "- when: testwerk\n"
            f"- evidence: {evidence}\n"
            "- date: 2026-12-20\n"
            "- status: active\n"
        )

    def test_adopt_folder_migrates_v01_projects_and_keeps_old_files(self):
        self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        projects = os.path.join(self.home, "projects")
        p1 = self.make_v01_file(
            os.path.join(projects, "alpha"),
            self.v01_text("Als een test faalt, dan draai je hem eerst", "2026-12-20, project Alpha"),
        )
        p2 = self.make_v01_file(
            os.path.join(projects, "beta"),
            "# Lessen\n\n"
            "## L-001 Als een test faalt, dan draai je hem eerst\n"
            "- when: testwerk\n- evidence: 2026-12-20, beta\n- date: 2026-12-20\n- status: active\n\n"
            "## L-002 Als een build faalt, dan lees je eerst de compilerfout\n"
            "- when: bouwwerk\n- evidence: 2026-12-21, beta\n- date: 2026-12-21\n- status: active\n",
        )
        before = {p1: read(p1), p2: read(p2)}
        code, out = self.cli("adopt-folder", projects)
        self.assertEqual(code, 2, out)
        self.assertIn("Nothing was changed", out)
        self.assertIn("will be flagged", out)
        self.assertEqual(read(os.path.join(self.wiki, "lessons.md")).count("## L-"), 0)
        self.assertEqual(read(p1), before[p1])

        code, out = self.cli("adopt-folder", projects, "--yes")
        self.assertEqual(code, 0, out)
        wiki_text = read(os.path.join(self.wiki, "lessons.md"))
        self.assertEqual(wiki_text.count("## L-"), 2, "the rule shared by both projects is added once")
        self.assertIn("Als een test faalt", wiki_text)
        self.assertIn("Als een build faalt", wiki_text)
        self.assertIn("- flag: mentions a client or project name", wiki_text)
        self.assertEqual(read(p1), before[p1], "old v0.1 file stays readable and unchanged")
        self.assertEqual(read(p2), before[p2])
        index = read(os.path.join(self.wiki, "index.md"))
        self.assertIn("[flagged]", index)

        code, out = self.cli("adopt-folder", projects, "--yes")
        self.assertEqual(code, 0, out)
        self.assertEqual(read(os.path.join(self.wiki, "lessons.md")), wiki_text)

        code, out = self.cli("adopt-folder", projects, "--yes", "--replace-old")
        self.assertEqual(code, 0, out)
        self.assertIn("Lessen verplaatst", read(p1))
        self.assertIn(os.path.join(self.wiki, "index.md"), read(p1))

    def test_adopt_rechecks_inside_the_lock_after_the_preview(self):
        self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        old = self.make_v01_file(
            os.path.join(self.home, "project-c"),
            self.v01_text("Als een test faalt, dan draai je hem eerst", "2026-12-20, proef"),
        )
        code, out = self.cli("adopt", old)
        self.assertEqual(code, 2, out)
        lessons_path = os.path.join(self.wiki, "lessons.md")
        code, out = self.lessons_cli(
            "add", "--rule", "Als een test faalt, dan draai je hem eerst",
            "--when", "testwerk", "--evidence", "2026-12-24, wiki", "--date", "2026-12-24",
            path=lessons_path,
        )
        self.assertEqual(code, 0, out)
        # the consent run recomputes the plan inside the lock; the rule added meanwhile stays one
        code, out = self.cli("adopt", old, "--yes", "--keep-old")
        self.assertEqual(code, 0, out)
        self.assertIn("skipped L-001", out)
        self.assertEqual(read(lessons_path).count("## L-"), 1)

    def test_adopt_folder_stops_on_undownloaded_file_and_changes_nothing(self):
        self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        projects = os.path.join(self.home, "projects")
        good = self.make_v01_file(
            os.path.join(projects, "alpha"),
            self.v01_text("Als een test faalt, dan draai je hem eerst", "2026-12-20, alpha"),
        )
        meta = os.path.join(projects, "beta", ".postmortem-this")
        os.makedirs(meta)
        with open(os.path.join(meta, ".lessons.md.icloud"), "w", encoding="utf-8") as f:
            f.write("placeholder")
        wiki_before = read(os.path.join(self.wiki, "lessons.md"))
        code, out = self.cli("adopt-folder", projects, "--yes")
        self.assertEqual(code, 7, out)
        self.assertIn("iCloud placeholder", out)
        self.assertIn("nothing was changed", out)
        self.assertEqual(read(os.path.join(self.wiki, "lessons.md")), wiki_before)
        self.assertEqual(read(good), self.v01_text("Als een test faalt, dan draai je hem eerst", "2026-12-20, alpha"))
        self.assertFalse(os.path.exists(os.path.join(projects, "beta", ".postmortem-this", "lessons.md")))

    def lessons_cli(self, *args, path=None):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = self.lessons_mod.main(["--lessons", path, *args])
        return code, buf.getvalue()

    def test_adopt_without_wiki_is_an_error(self):
        old_path = self.make_v01_file(
            os.path.join(self.home, "p"), "# Lessen\n\n## L-001 Als x, dan y\n- when: a\n"
        )
        code, out = self.cli("adopt", old_path, "--yes")
        self.assertEqual(code, 7, out)
        self.assertIn("no wiki configured", out)

    @unittest.skipIf(os.name != "posix" or os.geteuid() == 0, "needs a non-root POSIX user")
    def test_init_in_readonly_folder_changes_nothing(self):
        ro = os.path.join(self.home, "readonly")
        os.makedirs(ro)
        os.chmod(ro, 0o555)
        try:
            code, out = self.cli("init", "--path", os.path.join(ro, "wiki"), "--language", "nl", "--yes")
            self.assertEqual(code, 2, out)
            self.assertIn("nothing was changed", out)
            self.assertNotIn("Traceback", out)
            self.assertEqual(os.listdir(ro), [])
            self.assertFalse(os.path.exists(os.path.join(self.home, "config", "config.json")))
        finally:
            os.chmod(ro, 0o755)

    @unittest.skipIf(os.name != "posix" or os.geteuid() == 0, "needs a non-root POSIX user")
    def test_readonly_wiki_refuses_report_and_index_without_changing_anything(self):
        code, out = self.cli("init", "--path", self.wiki, "--language", "nl", "--yes")
        self.assertEqual(code, 0, out)
        report = os.path.join(self.home, "report.md")
        with open(report, "w", encoding="utf-8") as f:
            f.write(GOOD_REPORT)
        before = {
            name: read(os.path.join(self.wiki, name)) for name in ("index.md", "lessons.md")
        }
        os.chmod(self.wiki, 0o555)
        try:
            for args in (("report", report, "--yes"), ("index",)):
                code, out = self.cli(*args)
                self.assertEqual(code, 7, f"{args}: {out}")
                self.assertIn("nothing was changed", out)
                self.assertNotIn("Traceback", out)
            self.assertEqual(os.listdir(os.path.join(self.wiki, "reports")), [])
        finally:
            os.chmod(self.wiki, 0o755)
        for name, text in before.items():
            self.assertEqual(read(os.path.join(self.wiki, name)), text)

    def test_second_process_finds_the_wiki_without_project_context(self):
        wiki = os.path.join(self.home, "Notes", "postmortem-this")
        # A clean environment: only HOME, so the config has to be found at its default
        # location under the user home, never through the repo or the current folder.
        env = {"HOME": self.home, "PATH": os.environ.get("PATH", "/usr/bin:/bin")}
        first = tempfile.mkdtemp(dir=self.home)
        result = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "wiki.py"), "init", "--path", wiki,
             "--language", "nl", "--yes"],
            cwd=first, env=env, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        config = os.path.join(self.home, ".postmortem-this", "config.json")
        self.assertTrue(os.path.exists(config))
        self.assertFalse(os.path.abspath(config).startswith(os.path.abspath(ROOT)))

        # A new, empty project folder with a second process: status, then a lesson.
        project_b = os.path.join(self.home, "project-b")
        os.makedirs(project_b)
        result = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "wiki.py"), "status"],
            cwd=project_b, env=env, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(wiki, result.stdout)
        result = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "lessons.py"), "add",
             "--rule", "Als een test faalt, dan lees je eerst de foutmelding",
             "--when", "testwerk", "--evidence", "2026-12-24, proef tweede proces"],
            cwd=project_b, env=env, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("L-001", read(os.path.join(wiki, "lessons.md")))
        self.assertIn("L-001", read(os.path.join(wiki, "index.md")))
        self.assertEqual(os.listdir(project_b), [])


if __name__ == "__main__":
    unittest.main()
