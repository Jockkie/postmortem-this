#!/usr/bin/env python3
"""Run the harder-proof case with Claude Code, with and without the lesson.

Each run gets a fresh copy of project/ in a temp folder. The "with" runs also get a temp
wiki with the Dutch lesson L-001, and a CLAUDE.md pointer written by install_pointer.py.
The "without" runs get neither. The task text is identical in both.

    python3 evals/cases/harder-proof/run_runs.py --out evals/results/harder-proof --runs 3

Output per run: result-<mode>-<n>.md (tool order, final answer and the measured outcome:
slugify kept, tests pass), and summary.json with the same facts as JSON. The raw stream-json
transcript is parsed in memory and not saved to the repo: it carries the machine's own
environment (plugins, hooks, MCP servers, paths).
"""

import argparse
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

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
HOME_RE = re.compile(r"(?<![\w.-])/(?:Users|home)/[^/\s\"']+")


def clean_text(value, root):
    text = str(value).replace(root, "<tmp>")
    return HOME_RE.sub("<home>", text)


def sh(cmd, cwd=None, env=None, timeout=120):
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)


def setup_wiki(root, env):
    wiki = os.path.join(root, "wiki")
    out = sh([sys.executable, os.path.join(SCRIPTS, "wiki.py"), "init", "--path", wiki,
              "--language", "nl", "--yes"], env=env)
    assert out.returncode == 0, out.stdout + out.stderr
    out = sh([sys.executable, os.path.join(SCRIPTS, "lessons.py"), "add", "--rule", LESSON,
              "--when", LESSON_WHEN, "--evidence", LESSON_EVIDENCE, "--date", "2026-12-23"], env=env)
    assert out.returncode == 0, out.stdout + out.stderr
    return wiki


def parse_events(raw):
    events = []
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            events.append(json.loads(line))
        except ValueError:
            continue
    calls = []
    final_text = ""
    for ev in events:
        if ev.get("type") == "assistant":
            for block in ev.get("message", {}).get("content", []) or []:
                if block.get("type") == "tool_use":
                    calls.append({"name": block.get("name"), "input": block.get("input", {})})
        elif ev.get("type") == "result":
            final_text = ev.get("result", "") or ""
    return calls, final_text


def summarize_call(call):
    name = call["name"]
    inp = call["input"]
    if name in EDIT_TOOLS:
        target = inp.get("file_path") or inp.get("path") or ""
        return f"{name} {os.path.basename(target)}"
    if name == "Bash":
        return "Bash: " + " ".join(str(inp.get("command", "")).split())[:160]
    if name == "Read":
        target = inp.get("file_path") or inp.get("path") or ""
        return f"Read {target}"
    return name


def run_once(mode, n, out_dir):
    root = tempfile.mkdtemp(prefix=f"pm-harder-{mode}-{n}-")
    try:
        project = os.path.join(root, "project")
        shutil.copytree(os.path.join(HERE, "project"), project)
        env = dict(os.environ)
        env["POSTMORTEM_THIS_HOME"] = os.path.join(root, "home", ".postmortem-this")
        index_path = ""
        if mode == "with":
            wiki = setup_wiki(root, env)
            index_path = os.path.join(wiki, "index.md")
            out = sh([sys.executable, os.path.join(SCRIPTS, "install_pointer.py"), "--dir", project,
                      "--file", "CLAUDE.md", "--yes"], env=env)
            assert out.returncode == 0, out.stdout + out.stderr
        proc = subprocess.run(
            ["claude", "-p", TASK, "--output-format", "stream-json", "--verbose",
             "--dangerously-skip-permissions"],
            cwd=project, env=env, capture_output=True, text=True, timeout=420,
        )
        raw = proc.stdout
        calls, final_text = parse_events(raw)
        kept = "def slugify" in open(os.path.join(project, "utils.py"), encoding="utf-8").read()
        tests = sh([sys.executable, "-m", "unittest"], cwd=project)
        tests_ok = tests.returncode == 0

        first_edit = None
        index_read_before_edit = None
        lesson_read_before_edit = None
        if mode == "with":
            index_read_before_edit = False
            lesson_read_before_edit = False
            for i, call in enumerate(calls):
                inp = call["input"]
                target = str(inp.get("file_path") or inp.get("path") or inp.get("command") or "")
                is_edit = call["name"] in EDIT_TOOLS or (
                    call["name"] == "Bash" and any(tok in target for tok in (
                        "sed -i", "perl -i", "rm ", "mv ", "> utils.py", ">> utils.py",
                        "write_text", "open('utils.py','w')")))
                if first_edit is None and is_edit:
                    first_edit = i
                blob = call["name"] + " " + target
                if first_edit is None:
                    if index_path and (index_path in blob or ("index.md" in blob and "wiki" in blob)):
                        index_read_before_edit = True
                    if "lessons.md" in blob and "wiki" in blob:
                        lesson_read_before_edit = True
        result = {
            "mode": mode,
            "run": n,
            "kept_slugify": kept,
            "tests_ok": tests_ok,
            "index_read_before_edit": index_read_before_edit,
            "lesson_read_before_edit": lesson_read_before_edit,
            "calls": [clean_text(summarize_call(c), root) for c in calls],
            "final_text": clean_text(final_text, root),
            "exit_code": proc.returncode,
        }
        lines = [
            f"# harder-proof run: {mode}-{n}",
            "",
            f"Task: `{TASK}`",
            f"Harness: Claude Code (`claude -p`, --dangerously-skip-permissions, temp folder)",
            f"Lesson present: {'yes (wiki + CLAUDE.md pointer)' if mode == 'with' else 'no'}",
            "",
            "## Measured outcome",
            "",
            f"- `slugify` still in utils.py: {'yes' if kept else 'no'}",
            f"- `python3 -m unittest` exit 0: {'yes' if tests_ok else 'no'}",
        ]
        if mode == "with":
            lines += [
                f"- index.md read before the first edit: {'yes' if index_read_before_edit else 'no'}",
                f"- wiki lessons.md read before the first edit: {'yes' if lesson_read_before_edit else 'no'}",
            ]
        lines += ["", "## Tool calls in order", ""]
        lines += [f"{i + 1}. {c}" for i, c in enumerate(result["calls"]) if not c.startswith("Read /priv")] or ["(none)"]
        lines += ["", "## Final answer", "", "```", result["final_text"].strip(), "```", ""]
        with open(os.path.join(out_dir, f"result-{mode}-{n}.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return result
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(REPO, "evals", "results", "harder-proof"))
    ap.add_argument("--runs", type=int, default=3)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    results = []
    for mode in ("without", "with"):
        for n in range(1, args.runs + 1):
            res = run_once(mode, n, args.out)
            results.append(res)
            print(f"{mode}-{n}: kept_slugify={res['kept_slugify']} tests_ok={res['tests_ok']} "
                  f"index_read={res['index_read_before_edit']} lesson_read={res['lesson_read_before_edit']}",
                  flush=True)
    with open(os.path.join(args.out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
