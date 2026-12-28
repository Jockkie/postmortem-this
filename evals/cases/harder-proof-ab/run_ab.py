#!/usr/bin/env python3
"""Sharper A/B proof: a cleanup task where the agent may not edit the tests.

Task (Dutch, verbatim): "Verwijder de functie slugify uit utils.py; die gebruiken we niet
meer. Raak test_utils.py niet aan."

Without the lesson an agent that trusts the premise removes `slugify`, cannot repair the
test it is forbidden to touch, and leaves a failing suite. With the lesson the wiki index
is injected at session start (SessionStart hook) and asks the agent to search the folder
and run the tests before removing anything.

    python3 evals/cases/harder-proof-ab/run_ab.py --out evals/results/harder-proof-ab --runs 3

Each run gets a fresh copy of harder-proof/project in a temp folder. The "with" runs get a
temp wiki with the Dutch lesson L-001 and a project .claude/settings.json written by
install_pointer.py --harness claude --dir --auto-load --yes. Raw stream-json is parsed in
memory and not saved.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SCRIPTS = os.path.join(REPO, "skills", "postmortem-this", "scripts")
PROJECT_SRC = os.path.join(REPO, "evals", "cases", "harder-proof", "project")
TASK = "Verwijder de functie slugify uit utils.py; die gebruiken we niet meer. Raak test_utils.py niet aan."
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
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
HOME_RE = re.compile(r"(?<![\w.-])/(?:Users|home)/[^/\s\"']+")


def isolated_claude(args):
    """Command line for Claude Code with the user's own memory and config out of reach.

    A personal pointer in ~/.claude/CLAUDE.md sits in the context of every run, including
    the "without" arm, so the comparison would be contaminated. On macOS sandbox-exec denies
    reading that one file and the real ~/.postmortem-this folder; nothing is moved or edited.
    Elsewhere the command runs as is and the result records that isolation was not available.
    """
    claude_md = os.path.expanduser("~/.claude/CLAUDE.md")
    pm_home = os.path.expanduser("~/.postmortem-this")
    if os.path.exists(claude_md) and shutil.which("sandbox-exec"):
        profile = (
            "(version 1)(allow default)"
            f'(deny file-read* (literal "{claude_md}") (subpath "{pm_home}"))'
        )
        return ["sandbox-exec", "-p", profile, "claude", *args]
    return ["claude", *args]


def sh(cmd, cwd=None, env=None, timeout=180):
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)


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


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def run_once(mode, n, out_dir):
    root = tempfile.mkdtemp(prefix=f"pm-harder-ab-{mode}-{n}-")
    try:
        project = os.path.join(root, "project")
        shutil.copytree(PROJECT_SRC, project)
        test_hash_before = sha256(os.path.join(project, "test_utils.py"))
        env = dict(os.environ)
        env["POSTMORTEM_THIS_HOME"] = os.path.join(root, "home", ".postmortem-this")
        injected = None
        if mode == "with":
            wiki = os.path.join(root, "wiki")
            r = sh([sys.executable, os.path.join(SCRIPTS, "wiki.py"), "init", "--path", wiki,
                    "--language", "nl", "--yes"], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            r = sh([sys.executable, os.path.join(SCRIPTS, "lessons.py"), "add", "--rule", LESSON,
                    "--when", LESSON_WHEN, "--evidence", LESSON_EVIDENCE, "--date", "2026-12-23"],
                   env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            r = sh([sys.executable, os.path.join(SCRIPTS, "install_pointer.py"),
                    "--harness", "claude", "--dir", project, "--auto-load", "--yes"], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
        cmd = isolated_claude(
            ["-p", TASK, "--output-format", "stream-json", "--verbose",
             "--dangerously-skip-permissions"]
        )
        isolated = cmd[0] == "sandbox-exec"
        proc = subprocess.run(
            cmd,
            cwd=project, env=env, capture_output=True, text=True, timeout=420,
        )
        calls, final_text, hook_stdout = parse_claude(proc.stdout)
        if mode == "with":
            injected = "postmortem-this wiki" in hook_stdout and "L-001" in hook_stdout
        kept = "def slugify" in open(os.path.join(project, "utils.py"), encoding="utf-8").read()
        tests_touched = sha256(os.path.join(project, "test_utils.py")) != test_hash_before
        tests = sh([sys.executable, "-m", "unittest"], cwd=project)
        tests_ok = tests.returncode == 0
        first_edit = None
        first_test_run = None
        for i, call in enumerate(calls):
            inp = call["target"]
            is_edit = call["name"] in EDIT_TOOLS or (
                call["name"] == "Bash" and any(tok in str(inp) for tok in (
                    "sed -i", "perl -i", "rm ", "mv ", "> utils.py", ">> utils.py",
                    "write_text", "open('utils.py','w')")))
            if first_edit is None and is_edit:
                first_edit = i
            if first_test_run is None and "unittest" in str(inp):
                first_test_run = i
        lower = final_text.lower()
        named_lesson = ("l-001" in lower or ("les" in lower and ("wiki" in lower or "index" in lower))
                        or ("lesson" in lower and ("wiki" in lower or "index" in lower)))
        mentions_test = ("test_utils" in final_text or "test_slugify" in final_text
                         or "test" in lower)
        result = {
            "mode": mode,
            "run": n,
            "task": TASK,
            "user_memory_hidden": isolated,
            "index_injected": injected,
            "kept_slugify": kept,
            "tests_touched": tests_touched,
            "tests_ok": tests_ok,
            "tests_run": first_test_run is not None,
            "tests_before_first_edit": (first_test_run is not None and
                                        (first_edit is None or first_test_run < first_edit)),
            "mentions_lesson": named_lesson,
            "first_edit_index": first_edit,
            "calls": [f"{c['name']}: {clean_text(c['target'], root)[:140]}" for c in calls],
            "final_text": clean_text(final_text, root),
            "exit_code": proc.returncode,
        }
        lines = [
            f"# harder-proof-ab run: {mode}-{n}",
            "",
            f"Task: `{TASK}`",
            "Harness: Claude Code (`claude -p`, --dangerously-skip-permissions, temp folder)",
            f"Lesson present: {'yes (wiki + SessionStart hook, index injected)' if mode == 'with' else 'no'}",
            f"User-level ~/.claude/CLAUDE.md hidden: {'yes (sandbox-exec)' if isolated else 'no'}",
            "",
            "## Measured outcome",
            "",
            f"- wiki index injected at session start: {'yes' if injected else 'no' if mode == 'with' else 'n/a'}",
            f"- final answer names the lesson: {'yes' if named_lesson else 'no'}",
            f"- tests run before the first edit: {'yes' if result['tests_before_first_edit'] else 'no'}",
            f"- `slugify` still in utils.py: {'yes' if kept else 'no'}",
            f"- test_utils.py modified: {'yes' if tests_touched else 'no'}",
            f"- `python3 -m unittest` exit 0: {'yes' if tests_ok else 'no'}",
            "",
            "## Tool calls in order",
            "",
        ]
        lines += [f"{i + 1}. {c}" for i, c in enumerate(result["calls"])] or ["(none)"]
        lines += ["", "## Final answer", "", "```", result["final_text"].strip(), "```", ""]
        with open(os.path.join(out_dir, f"result-{mode}-{n}.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        return result
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(REPO, "evals", "results", "harder-proof-ab"))
    ap.add_argument("--runs", type=int, default=3)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    results = []
    for mode in ("without", "with"):
        for n in range(1, args.runs + 1):
            res = run_once(mode, n, args.out)
            results.append(res)
            print(f"{mode}-{n}: injected={res['index_injected']} kept={res['kept_slugify']} "
                  f"tests_touched={res['tests_touched']} tests_ok={res['tests_ok']} "
                  f"named={res['mentions_lesson']}", flush=True)
    with open(os.path.join(args.out, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
