import contextlib
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest

from _load import ROOT, load, read

SKILL_SCRIPTS = os.path.join(ROOT, "skills", "postmortem-this", "scripts")


def hermes_pre_llm_call(platform="cli", is_first_turn=True, kanban_task_id=""):
    """The stdin payload Hermes sends to a pre_llm_call shell hook.

    Shape from agent/shell_hooks/wire.py (_serialize_payload: top-level keys plus
    everything else under extra) and agent/turn_context.py (_collect_pre_llm_call_context).
    """
    return {
        "hook_event_name": "pre_llm_call",
        "tool_name": None,
        "tool_input": None,
        "session_id": "local-5e08ce6a",
        "cwd": "/tmp/project",
        "profile": "default",
        "extra": {
            "task_id": "local-5e08ce6a",
            "turn_id": "local-5e08ce6a:local-5e08ce6a:8f56ae12",
            "user_message": "Zeg alleen het woord: hallo",
            "conversation_history": [],
            "is_first_turn": is_first_turn,
            "model": "gpt-4",
            "platform": platform,
            "sender_id": "uid:501",
            "telemetry_schema_version": "hermes.observer.v1",
            "kanban_task_id": kanban_task_id,
        },
    }


class AutoLoadTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = self.tmp.name
        self.hermes_home = os.path.join(self.home, "hermes-home")
        os.makedirs(self.hermes_home, exist_ok=True)
        self.saved = {
            k: os.environ.get(k)
            for k in ("HOME", "HERMES_HOME", "POSTMORTEM_THIS_HOME", "CLAUDE_CONFIG_DIR")
        }
        os.environ["HOME"] = self.home
        os.environ["HERMES_HOME"] = self.hermes_home
        os.environ["POSTMORTEM_THIS_HOME"] = os.path.join(self.home, "config")
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
        self.mod = load("install_pointer")
        self.index = os.path.join(self.home, "vault", "postmortem-this", "index.md")
        os.makedirs(os.path.dirname(self.index), exist_ok=True)
        with open(self.index, "w", encoding="utf-8") as fh:
            fh.write("# postmortem-this wiki\n\nL-001 If X, then Y. (when: test tasks)\n")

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

    def run_hook(self, payload):
        script = self.mod.hook_script_path()
        proc = subprocess.run(
            [sys.executable, script, self.index],
            input=json.dumps(payload), capture_output=True, text=True, timeout=30,
        )
        return proc.returncode, proc.stdout

    # Claude Code

    def test_claude_preview_changes_nothing(self):
        code, out = self.cli("--harness", "claude", "--auto-load", "--index", self.index)
        self.assertEqual(code, 2, out)
        self.assertIn("consent required", out)
        self.assertIn("SessionStart", out)
        self.assertFalse(os.path.exists(os.path.join(self.home, ".claude", "settings.json")))
        self.assertFalse(os.path.exists(self.mod.hook_script_path()))

    def test_claude_yes_installs_session_start_hook(self):
        code, out = self.cli("--harness", "claude", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        settings_path = os.path.join(self.home, ".claude", "settings.json")
        data = json.loads(read(settings_path))
        entries = data["hooks"]["SessionStart"][0]["hooks"]
        self.assertEqual(entries[0]["type"], "command")
        self.assertIn("postmortem-this-index.py", entries[0]["command"])
        script = self.mod.hook_script_path()
        self.assertTrue(os.path.exists(script))
        self.assertTrue(os.stat(script).st_mode & stat.S_IXUSR)
        code, out = self.cli("--harness", "claude", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("already present", out)
        self.assertEqual(read(settings_path), json.dumps(data, indent=2) + "\n")

    def test_claude_keeps_other_settings_and_hooks(self):
        folder = os.path.join(self.home, ".claude")
        os.makedirs(folder, exist_ok=True)
        original = {
            "model": "sonnet",
            "hooks": {
                "SessionStart": [{"hooks": [{"type": "command", "command": "echo mine"}]}],
                "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "true"}]}],
            },
        }
        path = os.path.join(folder, "settings.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(original, fh, indent=2)
        code, out = self.cli("--harness", "claude", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        data = json.loads(read(path))
        self.assertEqual(data["model"], "sonnet")
        self.assertIn("PreToolUse", data["hooks"])
        commands = [
            h["command"]
            for group in data["hooks"]["SessionStart"]
            for h in group["hooks"]
        ]
        self.assertIn("echo mine", commands)
        self.assertTrue(any("postmortem-this-index.py" in c for c in commands))

    def test_claude_invalid_settings_refused(self):
        folder = os.path.join(self.home, ".claude")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, "settings.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{not json")
        code, out = self.cli("--harness", "claude", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 7, out)
        self.assertIn("left unchanged", out)
        self.assertEqual(read(path), "{not json")
        self.assertFalse(os.path.exists(self.mod.hook_script_path()))

    def test_claude_dir_mode_targets_project_settings(self):
        project = os.path.join(self.home, "proj")
        os.makedirs(project)
        code, out = self.cli(
            "--harness", "claude", "--dir", project, "--auto-load", "--index", self.index, "--yes"
        )
        self.assertEqual(code, 0, out)
        data = json.loads(read(os.path.join(project, ".claude", "settings.json")))
        self.assertIn("SessionStart", data["hooks"])
        self.assertFalse(os.path.exists(os.path.join(self.home, ".claude", "settings.json")))

    # Hermes Agent

    def test_hermes_preview_changes_nothing(self):
        code, out = self.cli("--harness", "hermes", "--auto-load", "--index", self.index)
        self.assertEqual(code, 2, out)
        self.assertIn("pre_llm_call", out)
        self.assertFalse(os.path.exists(os.path.join(self.hermes_home, "config.yaml")))
        self.assertFalse(os.path.exists(self.mod.hook_script_path()))

    def test_hermes_yes_adds_pre_llm_call_hook(self):
        code, out = self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        body = read(os.path.join(self.hermes_home, "config.yaml"))
        self.assertIn("hooks:\n  pre_llm_call:\n", body)
        self.assertIn("postmortem-this-index.py", body)
        self.assertNotIn("hooks_auto_accept", body)
        code, out = self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("already present", out)

    def test_hermes_install_reports_allowlist_status_and_the_step_needed(self):
        code, out = self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("installed the session-start hook", out)
        self.assertIn("not allowlisted yet", out)
        self.assertIn("hermes hooks list", out)
        self.assertIn("--accept-hooks", out)
        self.assertIn("does not write the allowlist", out)
        allowlist = os.path.join(self.hermes_home, "shell-hooks-allowlist.json")
        self.assertFalse(os.path.exists(allowlist), "the installer must not write the allowlist")
        code, out = self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("already present", out)
        self.assertIn("not allowlisted yet", out)

    def test_hermes_install_reports_an_approved_hook(self):
        command = self.mod.hook_command(self.index, "en")
        allowlist = os.path.join(self.hermes_home, "shell-hooks-allowlist.json")
        with open(allowlist, "w", encoding="utf-8") as fh:
            json.dump({"approvals": [{
                "event": "pre_llm_call",
                "command": command,
                "approved_at": "2026-12-27T11:37:53.294703Z",
                "script_mtime_at_approval": "2026-12-27T11:36:40.871438Z",
            }]}, fh)
        code, out = self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("allowlist: allowed in " + allowlist, out)
        self.assertIn("2026-12-27T11:37:53.294703Z", out)
        self.assertNotIn("not allowlisted", out)

    def test_hermes_install_reports_an_unreadable_allowlist(self):
        allowlist = os.path.join(self.hermes_home, "shell-hooks-allowlist.json")
        with open(allowlist, "w", encoding="utf-8") as fh:
            fh.write("{not json")
        code, out = self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("could not read " + allowlist, out)
        self.assertEqual(read(allowlist), "{not json", "the installer must not rewrite it")

    def test_hermes_preview_names_the_allowlist_step(self):
        code, out = self.cli("--harness", "hermes", "--auto-load", "--index", self.index)
        self.assertEqual(code, 2, out)
        self.assertIn("hermes hooks list", out)
        self.assertIn("--accept-hooks", out)

    def test_hermes_keeps_existing_config_and_hooks(self):
        path = os.path.join(self.hermes_home, "config.yaml")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(
                "model: test\n"
                "hooks_auto_accept: false\n"
                "hooks:\n"
                "  pre_tool_call:\n"
                "    - matcher: \"terminal\"\n"
                "      command: \"echo block\"\n"
                "other:\n"
                "  keep: yes\n"
            )
        code, out = self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        body = read(path)
        self.assertIn("model: test\n", body)
        self.assertIn("hooks_auto_accept: false\n", body)
        self.assertIn("pre_tool_call:", body)
        self.assertIn("echo block", body)
        self.assertIn("pre_llm_call:", body)
        self.assertIn("postmortem-this-index.py", body)
        self.assertIn("other:\n  keep: yes\n", body)
        code, out = self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        self.assertEqual(read(path), body)

    def test_hermes_appends_to_existing_pre_llm_call_list(self):
        path = os.path.join(self.hermes_home, "config.yaml")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(
                "hooks:\n"
                "  pre_llm_call:\n"
                "    - command: \"echo mine\"\n"
                "      timeout: 5\n"
                "web:\n"
                "  backend: firecrawl\n"
            )
        code, out = self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        self.assertEqual(code, 0, out)
        body = read(path)
        self.assertIn("echo mine", body)
        self.assertIn("postmortem-this-index.py", body)
        self.assertLess(body.index("echo mine"), body.index("postmortem-this-index.py"))
        self.assertIn("web:\n  backend: firecrawl\n", body)
        self.assertEqual(body.count("pre_llm_call:"), 1)

    def test_hermes_rejects_project_dir(self):
        project = os.path.join(self.home, "proj")
        os.makedirs(project)
        code, out = self.cli(
            "--harness", "hermes", "--dir", project, "--auto-load", "--index", self.index, "--yes"
        )
        self.assertEqual(code, 2, out)
        self.assertIn("HERMES_HOME", out)

    def test_unsupported_harness_for_auto_load(self):
        code, out = self.cli("--harness", "opencode", "--auto-load", "--index", self.index)
        self.assertEqual(code, 2, out)
        self.assertIn("no automatic loader", out)

    # The installed hook script

    def test_hook_outputs_claude_session_start_context(self):
        self.cli("--harness", "claude", "--auto-load", "--index", self.index, "--yes")
        code, out = self.run_hook({"hook_event_name": "SessionStart", "session_id": "s1"})
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["hookSpecificOutput"]["hookEventName"], "SessionStart")
        self.assertIn("L-001", data["hookSpecificOutput"]["additionalContext"])
        self.assertIn("postmortem-this wiki", data["hookSpecificOutput"]["additionalContext"])

    def test_hook_outputs_hermes_context_only_on_first_turn(self):
        self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        code, out = self.run_hook(hermes_pre_llm_call("cli", is_first_turn=True))
        self.assertEqual(code, 0)
        self.assertIn("L-001", json.loads(out)["context"])
        code, out = self.run_hook(hermes_pre_llm_call("cli", is_first_turn=False))
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "")

    def test_hook_is_silent_in_hermes_cron_subagent_and_curator_runs(self):
        self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        for platform in ("cron", "subagent", "curator"):
            code, out = self.run_hook(hermes_pre_llm_call(platform))
            self.assertEqual(code, 0, platform)
            self.assertEqual(out.strip(), "", f"platform {platform} must stay silent")

    def test_hook_loads_in_hermes_kanban_and_interactive_runs(self):
        self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        for platform in ("kanban", "cli", "telegram", "desktop"):
            code, out = self.run_hook(hermes_pre_llm_call(platform))
            self.assertEqual(code, 0, platform)
            self.assertIn("L-001", json.loads(out)["context"], platform)

    def test_hook_hermes_instruction_asks_for_lessons_only_on_a_new_project_or_big_task(self):
        self.cli("--harness", "hermes", "--auto-load", "--index", self.index, "--yes")
        code, out = self.run_hook(hermes_pre_llm_call("cli"))
        self.assertEqual(code, 0)
        context = json.loads(out)["context"]
        self.assertIn("When this is a new project or a big task, put the lessons that match "
                      "first in your answer", context)
        self.assertIn("For a small question, do not mention lessons or this index", context)
        self.assertNotIn("Start your answer with the lessons that match this task", context)

    def test_hook_is_silent_on_missing_or_empty_index(self):
        self.cli("--harness", "claude", "--auto-load", "--index", self.index, "--yes")
        script = self.mod.hook_script_path()
        for target in (os.path.join(self.home, "none.md"),):
            proc = subprocess.run(
                [sys.executable, script, target],
                input=json.dumps({"hook_event_name": "SessionStart"}),
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout.strip(), "")
        with open(self.index, "w", encoding="utf-8"):
            pass
        code, out = self.run_hook({"hook_event_name": "SessionStart"})
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "")

    def test_hook_ignores_other_events(self):
        self.cli("--harness", "claude", "--auto-load", "--index", self.index, "--yes")
        code, out = self.run_hook({"hook_event_name": "PreToolUse"})
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "")


if __name__ == "__main__":
    unittest.main()
