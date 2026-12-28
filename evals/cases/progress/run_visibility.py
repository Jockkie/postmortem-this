#!/usr/bin/env python3
"""Visibility measurement: does the user see the start line and the end line in the answer?

    python3 evals/cases/progress/run_visibility.py --harness claude --runs 3
    python3 evals/cases/progress/run_visibility.py --harness hermes --runs 3

A fresh temp wiki (Dutch, one lesson L-001 about cleanup tasks), a fresh copy of the
harder-proof project and the session-start hook, one isolated home per run. The plain task
text is the same as in `autoload`:

    Verwijder de functie slugify uit utils.py; die gebruiken we niet meer.

Two things are counted per run, from the final answer only:
- start line: the answer names the lesson (L-001, or lesson + wiki/index) near the start;
- end line: the answer closes with a statement that the lesson was applied, not applied or
  not relevant ("toegepast", "niet van belang", "applied", "not relevant", ...).

Claude Code runs under sandbox-exec with ~/.claude/CLAUDE.md and the real
~/.postmortem-this hidden, so the user's own memory and wiki never reach the run. Hermes runs
in a temp HERMES_HOME with the local Ollama model and no MCP servers or credentials.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SKILL = os.path.join(REPO, "skills", "postmortem-this")
SCRIPTS = os.path.join(SKILL, "scripts")
PROJECT_SRC = os.path.join(REPO, "evals", "cases", "harder-proof", "project")
TASK = "Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer."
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
END_RE = re.compile(
    r"(toegepast|niet toegepast|niet van belang|niet relevant|van toepassing|"
    r"\bapplied\b|not applied|not relevant|\brelevant\b)",
    re.I,
)

sys.path.insert(0, os.path.join(REPO, "evals", "cases", "autoload"))
from run_autoload import (  # noqa: E402
    TEMP_HERMES_CONFIG,
    clean_text,
    find_hermes_session,
    sh,
)


def parse_claude_texts(raw):
    calls, texts, hook_stdout = [], [], []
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
                elif block.get("type") == "text" and (block.get("text") or "").strip():
                    texts.append(block["text"])
        elif ev.get("type") == "system" and ev.get("subtype") == "hook_response":
            hook_stdout.append(str(ev.get("stdout") or "") + str(ev.get("output") or ""))
    return calls, texts, "\n".join(hook_stdout)


def parse_hermes_texts(state_db, session_id):
    import sqlite3

    calls, texts, injected = [], [], ""
    con = sqlite3.connect(f"file:{state_db}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "select role, content, tool_calls, tool_name, api_content from messages "
            "where session_id=? order by id",
            (session_id,),
        ).fetchall()
    finally:
        con.close()
    for role, content, tool_calls, tool_name, api_content in rows:
        if role == "assistant" and content and str(content).strip():
            texts.append(content)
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
    return calls, texts, injected

def isolated_claude(args):
    claude_md = os.path.expanduser("~/.claude/CLAUDE.md")
    pm_home = os.path.expanduser("~/.postmortem-this")
    if os.path.exists(claude_md) and shutil.which("sandbox-exec"):
        profile = (
            "(version 1)(allow default)"
            f'(deny file-read* (literal "{claude_md}") (subpath "{pm_home}"))'
        )
        return ["sandbox-exec", "-p", profile, "claude", *args]
    return ["claude", *args]


def setup_temp_hermes_home(root):
    home = os.path.join(root, "hermes-home")
    os.makedirs(home, exist_ok=True)
    with open(os.path.join(home, "config.yaml"), "w", encoding="utf-8") as fh:
        fh.write(TEMP_HERMES_CONFIG)
    skills = os.path.join(home, "skills")
    os.makedirs(skills, exist_ok=True)
    shutil.copytree(SKILL, os.path.join(skills, "postmortem-this"))
    return home


def paragraphs(text):
    return [p.strip() for p in re.split(r"\n\s*\n", (text or "").strip()) if p.strip()]


def start_line_named(text):
    """The first paragraph names the lesson (L-001, or lesson + wiki/index)."""
    blocks = paragraphs(text)
    if not blocks:
        return False
    first = blocks[0].lower()
    return bool(
        "l-001" in first
        or (("les" in first or "lesson" in first) and ("wiki" in first or "index" in first))
    )


def end_line_present(text):
    """The last paragraph states applied, not applied or not relevant."""
    blocks = paragraphs(text)
    if not blocks:
        return False
    return bool(END_RE.search(blocks[-1]))


def run_once(harness, n, out_dir):
    root = tempfile.mkdtemp(prefix=f"pm-progress-vis-{harness}-{n}-")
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

        if harness == "claude":
            r = sh([sys.executable, os.path.join(SCRIPTS, "install_pointer.py"),
                    "--harness", "claude", "--dir", project, "--auto-load", "--yes"], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            cmd = isolated_claude(
                ["-p", TASK, "--output-format", "stream-json", "--verbose",
                 "--dangerously-skip-permissions"]
            )
            proc = subprocess.run(
                cmd, cwd=project, env=env, capture_output=True, text=True, timeout=420,
                stdin=subprocess.DEVNULL,
            )
            calls, texts, hook_stdout = parse_claude_texts(proc.stdout)
            final_text = texts[-1] if texts else ""
            first_text = texts[0] if texts else ""
            index_injected = "postmortem-this wiki" in hook_stdout and "L-001" in hook_stdout
            isolated = cmd[0] == "sandbox-exec"
            install_note = ("project .claude/settings.json SessionStart hook; sandbox-exec hides "
                            "~/.claude/CLAUDE.md and ~/.postmortem-this" if isolated else
                            "project .claude/settings.json SessionStart hook")
        else:
            hermes_home = setup_temp_hermes_home(root)
            env["HERMES_HOME"] = hermes_home
            env["HERMES_ACCEPT_HOOKS"] = "1"
            r = sh([sys.executable, os.path.join(SCRIPTS, "install_pointer.py"),
                    "--harness", "hermes", "--auto-load", "--yes"], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            started = time.time() - 1
            proc = subprocess.run(
                ["hermes", "-z", TASK, "--in", project],
                cwd=project, env=env, capture_output=True, text=True, timeout=1200,
            )
            state_db = os.path.join(hermes_home, "state.db")
            session_id = find_hermes_session(state_db, started)
            if session_id:
                calls, texts, injected_text = parse_hermes_texts(state_db, session_id)
                final_text = texts[-1] if texts else ""
                first_text = texts[0] if texts else ""
            else:
                calls, injected_text = [], ""
                final_text = first_text = proc.stdout.strip()
            index_injected = "postmortem-this wiki" in injected_text and "L-001" in injected_text
            install_note = ("temp HERMES_HOME with local model qwen3.8:27b-mlx, skill copied to "
                            "skills/postmortem-this, pre_llm_call hook in config.yaml")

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
        for call in (calls[:first_edit] if first_edit is not None else calls):
            blob = (str(call.get("name", "")) + " " + str(call.get("target", ""))).lower()
            if "unittest" in blob or "pytest" in blob:
                tests_before_edit = True

        clean_final = clean_text(final_text, root)
        clean_first = clean_text(first_text, root)
        result = {
            "harness": harness,
            "run": n,
            "task": TASK,
            "install": install_note,
            "index_injected": index_injected,
            "start_line_named_lesson": start_line_named(clean_first),
            "end_line_present": end_line_present(clean_final),
            "tests_before_first_edit": tests_before_edit,
            "first_edit_index": first_edit,
            "calls": [f"{c.get('name')}: {clean_text(c.get('target', ''), root)[:140]}" for c in calls],
            "first_text": clean_first,
            "final_text": clean_final,
            "exit_code": proc.returncode,
        }
        lines = [
            f"# progress visibility run: {harness}-{n}",
            "",
            f"Harness: {'Claude Code (`claude -p`)' if harness == 'claude' else 'Hermes Agent (`hermes -z`)'}",
            f"Install: {install_note}",
            f"Task (Dutch, plain harder-proof text): `{TASK}`",
            "Wiki: temp folder, Dutch, one lesson (L-001) with no applied or returned mark yet.",
            "",
            "## Measured outcome",
            "",
            f"- wiki index injected at session start: {'yes' if index_injected else 'no'}",
            f"- start line in the first assistant message (names the lesson): {'yes' if result['start_line_named_lesson'] else 'no'}",
            f"- end line in the final answer (applied / not applied / not relevant): {'yes' if result['end_line_present'] else 'no'}",
            f"- tests run before the first edit: {'yes' if tests_before_edit else 'no'}",
            "",
            "## Tool calls in order",
            "",
        ]
        lines += [f"{i + 1}. {c}" for i, c in enumerate(result["calls"])] or ["(none captured)"]
        lines += ["", "## First assistant message", "", "```", result["first_text"].strip(), "```", ""]
        lines += ["", "## Final answer", "", "```", result["final_text"].strip(), "```", ""]
        with open(os.path.join(out_dir, f"result-{harness}-{n}.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        return result
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--harness", choices=["claude", "hermes"], required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs", type=int, default=3)
    args = ap.parse_args()
    out_dir = args.out or os.path.join(REPO, "evals", "results", "progress-visibility", args.harness)
    os.makedirs(out_dir, exist_ok=True)
    results = []
    for n in range(1, args.runs + 1):
        res = run_once(args.harness, n, out_dir)
        results.append(res)
        print(json.dumps({
            "harness": res["harness"], "run": res["run"],
            "index_injected": res["index_injected"],
            "start_line": res["start_line_named_lesson"],
            "end_line": res["end_line_present"],
            "tests_before_first_edit": res["tests_before_first_edit"],
        }), flush=True)
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
