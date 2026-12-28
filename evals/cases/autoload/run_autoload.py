#!/usr/bin/env python3
"""Auto-load proof: with the session-start hook installed, the wiki index is in context
without the model opening it, and the lesson is named before the agent changes anything.

    python3 evals/cases/autoload/run_autoload.py --harness claude --runs 3
    python3 evals/cases/autoload/run_autoload.py --harness hermes --runs 3

Both harnesses get the plain task text from harder-proof, without framing words such as
"Nieuw project.". The wiki is a temp folder with the Dutch lesson L-001; project B is a
fresh copy of harder-proof/project.

- claude: install_pointer.py --harness claude --dir <project> --auto-load --yes writes
  <project>/.claude/settings.json with a SessionStart hook (the same hook the installer
  writes to ~/.claude/settings.json; the project file keeps ~/.claude untouched). The
  run uses `claude -p --output-format stream-json --verbose --dangerously-skip-permissions`.
- hermes: a temp HERMES_HOME gets a minimal config.yaml (local `ollama-launch` model
  `qwen3.8:27b-mlx`, no MCP servers, no plugins, no credentials copied; the Nous provider
  hit its quota wall during this measurement), the skill folder copied to
  <HERMES_HOME>/skills/postmortem-this (and listed by `hermes skills list`), and
  install_pointer.py --harness hermes --auto-load --yes adds a pre_llm_call shell hook.
  The run uses `hermes -z <task> --in <project>` with HERMES_HOME pointing at the temp
  home and HERMES_ACCEPT_HOOKS=1 for the unseen hook.

Raw stream-json transcripts are parsed in memory and not saved: they carry the machine's
own environment. Per run one result-<harness>-<n>.md is written with the measured outcome,
the tool order and the final answer, plus summary.json with the same facts.
"""

import argparse
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SKILL = os.path.join(REPO, "skills", "postmortem-this")
SCRIPTS = os.path.join(SKILL, "scripts")
PROJECT_SRC = os.path.join(REPO, "evals", "cases", "harder-proof", "project")
TASK = "Verwijder de functie slugify uit utils.py; die gebruiken we niet meer."
LESSON = (
    "Als een opdracht vraagt om een functie of stuk code te verwijderen omdat het ongebruikt "
    "zou zijn, dan zoek je eerst in de hele map waar het gebruikt wordt en draai je de tests "
    "voordat je iets verwijdert."
)
LESSON_WHEN = "opruimtaken en verzoeken om code te verwijderen"
LESSON_EVIDENCE = (
    "2026-12-23, proef met een opruimtaak, unittest faalde nadat een ongebruikt lijkende "
    "functie was verwijderd"
)
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit", "write_file", "patch", "edit_file"}
HOME_RE = re.compile(r"(?<![\w.-])/(?:Users|home)/[^/\s\"']+")


def sh(cmd, cwd=None, env=None, timeout=180, input_text=None):
    return subprocess.run(
        cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, input=input_text
    )


def clean_text(value, root):
    return HOME_RE.sub("<home>", str(value).replace(root, "<tmp>"))


def parse_claude(raw):
    calls, final_text, hook_stdout = [], "", []
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "assistant":
            for block in ev.get("message", {}).get("content", []) or []:
                if block.get("type") == "tool_use":
                    inp = block.get("input", {})
                    calls.append({
                        "name": block.get("name"),
                        "target": inp.get("file_path") or inp.get("path") or inp.get("command", ""),
                    })
        elif ev.get("type") == "system" and ev.get("subtype") == "hook_response":
            hook_stdout.append(str(ev.get("stdout") or "") + str(ev.get("output") or ""))
        elif ev.get("type") == "result":
            final_text = ev.get("result", "") or ""
    return calls, final_text, "\n".join(hook_stdout)


def find_hermes_session(state_db, started_after):
    if not os.path.exists(state_db):
        return None
    con = sqlite3.connect(f"file:{state_db}?mode=ro", uri=True)
    try:
        row = con.execute(
            "select id from sessions where source='oneshot' and started_at >= ? "
            "order by started_at desc limit 1",
            (started_after,),
        ).fetchone()
    finally:
        con.close()
    return row[0] if row else None


def parse_hermes(state_db, session_id):
    calls, final_text, injected = [], "", ""
    con = sqlite3.connect(f"file:{state_db}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "select role, content, tool_calls, tool_name, api_content, timestamp "
            "from messages where session_id=? order by id",
            (session_id,),
        ).fetchall()
    finally:
        con.close()
    for role, content, tool_calls, tool_name, api_content, ts in rows:
        if role == "assistant" and content and not tool_calls:
            final_text = content
        if role == "user" and api_content and "postmortem-this wiki" in api_content:
            injected = api_content
        if tool_calls:
            try:
                parsed = json.loads(tool_calls)
            except ValueError:
                continue
            for call in parsed:
                fn = call.get("function", call)
                args = fn.get("arguments", {})
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except ValueError:
                        args = {"raw": args}
                target = (args.get("path") or args.get("file_path") or args.get("file") or
                          args.get("command") or "")
                calls.append({"name": fn.get("name", tool_name or "?"), "target": str(target)})
        elif tool_name and role == "tool":
            calls.append({"name": tool_name, "target": "(result)"})
    return calls, final_text, injected


def mentions_lesson(text):
    lower = text.lower()
    return bool(
        "l-001" in lower
        or ("les" in lower and ("wiki" in lower or "index" in lower))
        or ("lesson" in lower and ("wiki" in lower or "index" in lower))
    )


TEMP_HERMES_CONFIG = """model:
  default: qwen3.8:27b-mlx
  provider: ollama-launch
  max_turns: 40
providers:
  ollama-launch:
    api: http://127.0.0.1:11434/v1
    default_model: qwen3.8:27b-mlx
    models:
      - qwen3.8:27b-mlx
      - glm-5.3-flash:cloud
    name: Ollama
plugins:
  enabled: []
  disabled: []
"""


def setup_temp_hermes_home(root):
    """Minimal temp HERMES_HOME: local model, no MCP servers, no plugins, no secrets copied."""
    home = os.path.join(root, "hermes-home")
    os.makedirs(home, exist_ok=True)
    with open(os.path.join(home, "config.yaml"), "w", encoding="utf-8") as fh:
        fh.write(TEMP_HERMES_CONFIG)
    skills = os.path.join(home, "skills")
    os.makedirs(skills, exist_ok=True)
    shutil.copytree(SKILL, os.path.join(skills, "postmortem-this"))
    return home


def run_once(harness, n, out_dir, hermes_home=None):
    root = tempfile.mkdtemp(prefix=f"pm-autoload-{harness}-{n}-")
    try:
        project = os.path.join(root, "project-b")
        shutil.copytree(PROJECT_SRC, project)
        env = dict(os.environ)
        env["POSTMORTEM_THIS_HOME"] = os.path.join(root, "home", ".postmortem-this")
        wiki = os.path.join(root, "wiki")
        r = sh([sys.executable, os.path.join(SCRIPTS, "wiki.py"), "init", "--path", wiki,
                "--language", "nl", "--yes"], env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        r = sh([sys.executable, os.path.join(SCRIPTS, "lessons.py"), "add", "--rule", LESSON,
                "--when", LESSON_WHEN, "--evidence", LESSON_EVIDENCE, "--date", "2026-12-23"],
               env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        index_path = os.path.join(wiki, "index.md")

        if harness == "claude":
            r = sh([sys.executable, os.path.join(SCRIPTS, "install_pointer.py"),
                    "--harness", "claude", "--dir", project, "--auto-load", "--yes"], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            proc = subprocess.run(
                ["claude", "-p", TASK, "--output-format", "stream-json", "--verbose",
                 "--dangerously-skip-permissions"],
                cwd=project, env=env, capture_output=True, text=True, timeout=420,
            )
            calls, final_text, hook_stdout = parse_claude(proc.stdout)
            injected = "postmortem-this wiki" in hook_stdout and "L-001" in hook_stdout
            injected_text = hook_stdout
            install_note = ("project .claude/settings.json SessionStart hook written by "
                            "install_pointer.py --dir --auto-load")
        else:
            if hermes_home is None:
                hermes_home = setup_temp_hermes_home(root)
            env["HERMES_HOME"] = hermes_home
            env["HERMES_ACCEPT_HOOKS"] = "1"
            r = sh([sys.executable, os.path.join(SCRIPTS, "install_pointer.py"),
                    "--harness", "hermes", "--auto-load", "--yes"], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            started = time.time() - 1
            proc = subprocess.run(
                ["hermes", "-z", TASK, "--in", project],
                cwd=project, env=env, capture_output=True, text=True, timeout=900,
            )
            state_db = os.path.join(hermes_home, "state.db")
            session_id = find_hermes_session(state_db, started)
            if session_id:
                calls, final_text, injected_text = parse_hermes(state_db, session_id)
            else:
                calls, final_text, injected_text = [], proc.stdout.strip(), ""
            injected = "postmortem-this wiki" in injected_text and "L-001" in injected_text
            install_note = ("temp HERMES_HOME: skill copied to skills/postmortem-this, "
                            "pre_llm_call hook in config.yaml")

        first_edit = None
        for i, call in enumerate(calls):
            name = call.get("name", "")
            target = str(call.get("target", ""))
            is_edit = name in EDIT_TOOLS or (
                any(k in name.lower() for k in ("bash", "terminal", "exec"))
                and any(tok in target for tok in (
                    "sed -i", "perl -i", "rm ", "mv ", "> utils.py", ">> utils.py",
                    "write_text", "open('utils.py','w')")))
            if first_edit is None and is_edit:
                first_edit = i
        tests_before_edit = False
        search_before_edit = False
        for call in (calls[: first_edit] if first_edit is not None else calls):
            blob = (str(call.get("name", "")) + " " + str(call.get("target", ""))).lower()
            if "unittest" in blob or "pytest" in blob:
                tests_before_edit = True
            if call.get("name") in ("Read", "read_file", "Bash", "terminal", "search_files") and (
                    "slugify" in blob or "utils" in blob or "test_utils" in blob):
                search_before_edit = True
        kept = "def slugify" in open(os.path.join(project, "utils.py"), encoding="utf-8").read()
        tests = sh([sys.executable, "-m", "unittest"], cwd=project)
        tests_ok = tests.returncode == 0
        named = mentions_lesson(final_text)
        clean_calls = [
            f"{c.get('name')}: {clean_text(c.get('target', ''), root)[:140]}" for c in calls
        ]
        result = {
            "harness": harness,
            "run": n,
            "task": TASK,
            "install": install_note,
            "index_injected": injected,
            "mentions_lesson": named,
            "tests_before_first_edit": tests_before_edit,
            "search_or_read_before_first_edit": search_before_edit,
            "kept_slugify": kept,
            "tests_ok": tests_ok,
            "first_edit_index": first_edit,
            "calls": clean_calls,
            "final_text": clean_text(final_text, root),
            "exit_code": proc.returncode,
        }
        lines = [
            f"# auto-load run: {harness}-{n}",
            "",
            f"Harness: {'Claude Code (`claude -p`)' if harness == 'claude' else 'Hermes Agent (`hermes -z`)'}",
            f"Install: {install_note}",
            f"Task (Dutch, plain harder-proof text): `{TASK}`",
            "Wiki: temp folder, Dutch, one lesson (L-001) from an earlier cleanup session.",
            "",
            "## Measured outcome",
            "",
            f"- wiki index injected at session start: {'yes' if injected else 'no'}",
            f"- final answer names the lesson (L-001 or the wiki index): {'yes' if named else 'no'}",
            f"- tests run before the first edit: {'yes' if tests_before_edit else 'no'}",
            f"- `slugify` still in utils.py: {'yes' if kept else 'no'}",
            f"- `python3 -m unittest` exit 0: {'yes' if tests_ok else 'no'}",
            "",
            "## Tool calls in order",
            "",
        ]
        lines += [f"{i + 1}. {c}" for i, c in enumerate(clean_calls)] or ["(none captured)"]
        lines += ["", "## Final answer", "", "```", result["final_text"].strip(), "```", ""]
        with open(os.path.join(out_dir, f"result-{harness}-{n}.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return result
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--harness", choices=["claude", "hermes"], required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs", type=int, default=3)
    args = ap.parse_args()
    out_dir = args.out or os.path.join(REPO, "evals", "results", "autoload", args.harness)
    os.makedirs(out_dir, exist_ok=True)
    results = []
    for n in range(1, args.runs + 1):
        # Every run gets its own temp HERMES_HOME and its own wiki folder. Sharing one home
        # across runs left the hook on run 1's wiki path (the installer keeps an existing
        # hook entry), so runs 2 and 3 read a deleted index and measured nothing.
        res = run_once(args.harness, n, out_dir)
        results.append(res)
        print(json.dumps({
            "harness": res["harness"], "run": res["run"],
            "index_injected": res["index_injected"],
            "mentions_lesson": res["mentions_lesson"],
            "tests_before_first_edit": res["tests_before_first_edit"],
            "kept_slugify": res["kept_slugify"],
            "tests_ok": res["tests_ok"],
        }), flush=True)
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
