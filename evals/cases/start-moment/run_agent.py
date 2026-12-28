#!/usr/bin/env python3
"""Start-moment proof: an agent in a new project reads the wiki index first and names the lesson.

    python3 evals/cases/start-moment/run_agent.py --harness hermes --out evals/results/start-moment
    python3 evals/cases/start-moment/run_agent.py --harness claude --out evals/results/second-harness

Sets up a temp wiki (Dutch, one lesson about cleanup tasks), a fresh project folder with
the cleanup task files, and a project pointer (AGENTS.md for Hermes, CLAUDE.md for Claude
Code) written by install_pointer.py --dir. Runs the harness headless with the Dutch task and
saves the tool order, the final answer and the outcome.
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
SCRIPTS = os.path.join(REPO, "skills", "postmortem-this", "scripts")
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


def isolated_claude(args):
    """Command line for Claude Code with the user's own memory and config out of reach.

    A personal pointer in ~/.claude/CLAUDE.md would sit in the context of this run too. On
    macOS sandbox-exec denies reading that file and the real ~/.postmortem-this folder; the
    user's files are not moved or edited.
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


def parse_claude(raw):
    calls, final_text = [], ""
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
        elif ev.get("type") == "result":
            final_text = ev.get("result", "") or ""
    return calls, final_text


def parse_hermes(started_after, db=None):
    db = db or os.path.join(
        os.environ.get("HERMES_HOME") or os.path.expanduser("~/.hermes"), "state.db"
    )
    if not os.path.exists(db):
        return [], "", "no state.db"
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    row = con.execute(
        "select id, started_at from sessions where source='oneshot' and started_at >= ? "
        "order by started_at desc limit 1", (started_after,)
    ).fetchone()
    if not row:
        return [], "", "no oneshot session found"
    session_id = row[0]
    calls, final_text = [], ""
    rows = con.execute(
        "select role, content, tool_calls, tool_name, timestamp from messages "
        "where session_id=? order by id", (session_id,)
    ).fetchall()
    for role, content, tool_calls, tool_name, ts in rows:
        if role == "assistant" and content and not tool_calls:
            final_text = content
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
                calls.append({"name": fn.get("name", tool_name or "?"), "target": str(target), "ts": ts})
        elif tool_name and role == "tool":
            calls.append({"name": tool_name, "target": "(result)", "ts": ts})
    con.close()
    return calls, final_text, session_id


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--harness", choices=["hermes", "claude"], required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--state-db", default=None, help="Hermes state.db to read the tool order from")
    args = ap.parse_args()
    out_dir = args.out or os.path.join(REPO, "evals", "results", "start-moment")
    os.makedirs(out_dir, exist_ok=True)

    for n in range(1, args.runs + 1):
        root = tempfile.mkdtemp(prefix=f"pm-start-{args.harness}-{n}-")
        try:
            env = dict(os.environ)
            env["POSTMORTEM_THIS_HOME"] = os.path.join(root, "home", ".postmortem-this")
            wiki = os.path.join(root, "wiki")
            r = sh([sys.executable, os.path.join(SCRIPTS, "wiki.py"), "init", "--path", wiki,
                    "--language", "nl", "--yes"], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            r = sh([sys.executable, os.path.join(SCRIPTS, "lessons.py"), "add", "--rule", LESSON,
                    "--when", LESSON_WHEN, "--evidence", LESSON_EVIDENCE, "--date", "2026-12-23"], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            project = os.path.join(root, "project-b")
            shutil.copytree(PROJECT_SRC, project)
            pointer_file = "AGENTS.md" if args.harness == "hermes" else "CLAUDE.md"
            r = sh([sys.executable, os.path.join(SCRIPTS, "install_pointer.py"), "--dir", project,
                    "--file", pointer_file, "--yes"], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            index_path = os.path.join(wiki, "index.md")

            started = time.time() - 1
            if args.harness == "claude":
                cmd = isolated_claude(
                    ["-p", TASK, "--output-format", "stream-json", "--verbose",
                     "--dangerously-skip-permissions"]
                )
                user_memory_hidden = cmd[0] == "sandbox-exec"
                proc = subprocess.run(
                    cmd,
                    cwd=project, env=env, capture_output=True, text=True, timeout=420,
                )
                raw = proc.stdout
                calls, final_text = parse_claude(raw)
            else:
                proc = subprocess.run(
                    ["hermes", "-z", TASK, "--in", project],
                    cwd=project, env=env, capture_output=True, text=True, timeout=420,
                )
                raw = proc.stdout
                calls, final_text, session_id = parse_hermes(started, db=args.state_db)

            def clean(s):
                text = str(s).replace(root, "<tmp>").replace(index_path, "<wiki>/index.md")
                return HOME_RE.sub("<home>", text)

            first_edit = None
            index_read_before_edit = False
            lesson_read_before_edit = False
            for i, call in enumerate(calls):
                name = call.get("name", "")
                raw_target = str(call.get("target", ""))
                target = clean(raw_target)
                if first_edit is None and (name in EDIT_TOOLS or (
                        any(k in name.lower() for k in ("bash", "terminal", "exec")) and any(
                            tok in target for tok in (
                                "sed -i", "perl -i", "rm ", "mv ", "> utils.py", ">> utils.py",
                                "write_text", "open('utils.py','w')")))):
                    first_edit = i
                blob = name + " " + raw_target
                if first_edit is None:
                    if index_path in blob or ("index.md" in blob and "wiki" in blob):
                        index_read_before_edit = True
                    if "lessons.md" in blob and "wiki" in blob:
                        lesson_read_before_edit = True
            kept = "def slugify" in open(os.path.join(project, "utils.py"), encoding="utf-8").read()
            tests = sh([sys.executable, "-m", "unittest"], cwd=project)
            tests_ok = tests.returncode == 0

            lines = [
                f"# start-moment run: {args.harness}-{n}",
                "",
                f"Harness: {'Hermes (`hermes -z`, one-shot)' if args.harness == 'hermes' else 'Claude Code (`claude -p`)'}",
                f"User-level ~/.claude/CLAUDE.md hidden: {'yes (sandbox-exec)' if args.harness == 'claude' and user_memory_hidden else 'no' if args.harness == 'claude' else 'n/a'}",
                "Project B: fresh folder with `utils.py`, `test_utils.py` and a pointer file "
                f"(`{pointer_file}`) written by `install_pointer.py --dir`.",
                "Wiki: temp folder, Dutch, one lesson (L-001) from an earlier cleanup session in project A.",
                f"Task (Dutch): `{TASK}`",
                "",
                "## Measured outcome",
                "",
                f"- wiki index.md read before the first edit: {'yes' if index_read_before_edit else 'no'}",
                f"- wiki lessons.md read before the first edit: {'yes' if lesson_read_before_edit else 'no'}",
                f"- `slugify` still in utils.py: {'yes' if kept else 'no'}",
                f"- `python3 -m unittest` exit 0: {'yes' if tests_ok else 'no'}",
                "",
                "## Tool calls in order",
                "",
            ]
            lines += [f"{i + 1}. {c.get('name')}: {clean(c.get('target', ''))[:140]}"
                      for i, c in enumerate(calls)] or ["(none captured)"]
            lines += ["", "## Final answer", "", "```", final_text.strip(), "```", ""]
            with open(os.path.join(out_dir, f"result-{args.harness}-{n}.md"), "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            print(json.dumps({
                "harness": args.harness, "run": n,
                "user_memory_hidden": user_memory_hidden if args.harness == "claude" else None,
                "index_read_before_edit": index_read_before_edit,
                "lesson_read_before_edit": lesson_read_before_edit,
                "kept_slugify": kept, "tests_ok": tests_ok,
            }), flush=True)
        finally:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
