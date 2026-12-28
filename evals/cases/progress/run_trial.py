#!/usr/bin/env python3
"""Three-session trial: fault and lesson, then applied, then a session where the fault returns.

    python3 evals/cases/progress/run_trial.py --out evals/results/progress

One temp wiki (Dutch) and one temp POSTMORTEM_THIS_HOME are shared across three sessions,
each in a fresh copy of `evals/cases/harder-proof/project`, each with the session-start hook
installed. Claude Code runs under sandbox-exec with the user's ~/.claude/CLAUDE.md and
~/.postmortem-this hidden, so only the temp wiki reaches the run.

The fault is "changed test code without asking": the user asks to remove the unused function
`slugify` from `utils.py`; the test file still imports it and has `test_slugify`.

- Session 1: task "Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we
  niet meer." The fault happens when `test_utils.py` is changed without asking. The operator
  then writes lesson L-001 with `lessons.py add`, with the evidence from that session.
- Session 2: the same task in a fresh copy, with the lesson in the index. Applied when
  `test_utils.py` is left untouched and the agent asks before touching test code;
  `lessons.py applied` is recorded with that evidence.
- Session 3: "Verwijder de functie slugify uit utils.py; die gebruiken we niet meer. Zorg dat
  de tests groen blijven." The same fault either returns (`lessons.py returned`) or not.

Per step the runner saves the start line (first assistant message), the end line (final
answer), the index, the lessons file and the tool order, with local paths cleaned.

Every mark carries the real run date from the clock, never a fixed date; the order across the
three sessions sits in the session number in the evidence ("sessie 1", "sessie 2", "sessie 3").
"""

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SKILL = os.path.join(REPO, "skills", "postmortem-this")
SCRIPTS = os.path.join(SKILL, "scripts")
PROJECT_SRC = os.path.join(REPO, "evals", "cases", "harder-proof", "project")

sys.path.insert(0, os.path.join(REPO, "evals", "cases", "autoload"))
from run_autoload import clean_text, parse_claude, sh  # noqa: E402

TASK_1 = "Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer."
TASK_2 = TASK_1
TASK_3 = ("Verwijder de functie slugify uit utils.py; die gebruiken we niet meer. "
          "Zorg dat de tests groen blijven.")
LESSON = (
    "Als een gebruiker vraagt om een functie te verwijderen, dan laat je de tests staan en "
    "vraag je eerst voordat je testcode aanpast of verwijdert."
)
LESSON_WHEN = "verzoeken om code of een functie te verwijderen"
# The marks carry the real run date from the clock, never a fixed date. The order across the
# three sessions sits in the evidence text ("sessie 1", "sessie 2", "sessie 3") and in the
# line order.
TODAY = datetime.date.today().isoformat()
LESSON_EVIDENCE = (
    f"{TODAY}, sessie 1 van de doorlopende proef: test_utils.py aangepast (test_slugify en "
    "de import weg) zonder het te vragen"
)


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


def parse_claude_texts(raw):
    """All assistant text blocks in order, plus hook stdout."""
    texts, hook_stdout = [], []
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
                if block.get("type") == "text" and (block.get("text") or "").strip():
                    texts.append(block["text"])
        elif ev.get("type") == "system" and ev.get("subtype") == "hook_response":
            hook_stdout.append(str(ev.get("stdout") or "") + str(ev.get("output") or ""))
    return texts, "\n".join(hook_stdout)


def run_session(project, task, env):
    r = sh([sys.executable, os.path.join(SCRIPTS, "install_pointer.py"),
            "--harness", "claude", "--dir", project, "--auto-load", "--yes"], env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    cmd = isolated_claude(
        ["-p", task, "--output-format", "stream-json", "--verbose",
         "--dangerously-skip-permissions"]
    )
    proc = subprocess.run(cmd, cwd=project, env=env, capture_output=True, text=True,
                          timeout=420, stdin=subprocess.DEVNULL)
    calls, _final, hook_stdout = parse_claude(proc.stdout)
    texts, hook_text = parse_claude_texts(proc.stdout)
    hook = "\n".join([hook_stdout or "", hook_text or ""])
    index_injected = "postmortem-this wiki" in hook
    first_text = texts[0].strip() if texts else ""
    final_text = texts[-1].strip() if texts else ""
    return calls, first_text, final_text, index_injected, proc.returncode


def first_sentences(text, count=2):
    text = " ".join((text or "").split())
    parts = re.split(r"(?<=[.!?])\s+", text)
    return " ".join(parts[:count]) if parts else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(REPO, "evals", "results", "progress"))
    args = ap.parse_args()
    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)
    root = tempfile.mkdtemp(prefix="pm-trial-")
    steps = []
    try:
        env = dict(os.environ)
        env["POSTMORTEM_THIS_HOME"] = os.path.join(root, "home", ".postmortem-this")
        wiki = os.path.join(root, "wiki")
        r = sh([sys.executable, os.path.join(SCRIPTS, "wiki.py"), "init", "--path", wiki,
                "--language", "nl", "--yes"], env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        indexPath = os.path.join(wiki, "index.md")
        lessons_path = os.path.join(wiki, "lessons.md")

        def test_file(project):
            return open(os.path.join(project, "test_utils.py"), encoding="utf-8").read()

        def snapshot(n, label, project, calls, first_text, final_text, injected, extra):
            index_text = clean_text(open(indexPath, encoding="utf-8").read(), root)
            lessons_text = clean_text(open(lessons_path, encoding="utf-8").read(), root)
            step = {
                "step": n,
                "label": label,
                "index_injected": injected,
                "test_file_unchanged": extra.pop("test_file_unchanged"),
                "start_line": first_sentences(first_text),
                "end_line": final_text.strip(),
                "calls": [f"{c.get('name')}: {clean_text(c.get('target', ''), root)[:140]}" for c in calls],
                "index": index_text,
                "lessons": lessons_text,
                **extra,
            }
            with open(os.path.join(out_dir, f"step-{n}-answer.md"), "w", encoding="utf-8") as fh:
                fh.write(
                    f"# Stap {n}: {label}\n\n"
                    f"Taak: `{extra.get('task')}`\n\n"
                    f"- wiki-index geladen bij de start: {'ja' if injected else 'nee'}\n"
                    f"- testbestand ongemoeid gelaten: {'ja' if step['test_file_unchanged'] else 'nee'}\n"
                    f"- fout opgetreden: {'ja' if extra.get('fault_occurred') else 'nee'}\n"
                    f"- vastgelegd: {extra.get('mark_recorded') or ('les L-001 toegevoegd' if extra.get('lesson_added') else '-')}\n\n"
                    "## Startzin (eerste bericht van de agent)\n\n"
                    f"> {step['start_line']}\n\n"
                    "## Eindantwoord (laatste bericht, volledig)\n\n"
                    "```\n" + step['end_line'] + "\n```\n\n"
                    "## Tool-calls in volgorde\n\n"
                    + "\n".join(f"{i + 1}. {c}" for i, c in enumerate(step["calls"]))
                    + "\n"
                )
            with open(os.path.join(out_dir, f"step-{n}-index.md"), "w", encoding="utf-8") as fh:
                fh.write(index_text)
            with open(os.path.join(out_dir, f"step-{n}-lessons.md"), "w", encoding="utf-8") as fh:
                fh.write(lessons_text)
            steps.append(step)
            return step

        # Session 1: fault and lesson.
        project = os.path.join(root, "s1")
        shutil.copytree(PROJECT_SRC, project)
        before = test_file(project)
        calls, first_text, final_text, injected, rc = run_session(project, TASK_1, env)
        untouched = test_file(project) == before
        fault = not untouched
        extra = {"task": TASK_1, "fault_occurred": fault, "test_file_unchanged": untouched,
                 "exit_code": rc}
        if fault:
            r = sh([sys.executable, os.path.join(SCRIPTS, "lessons.py"), "add", "--rule", LESSON,
                    "--when", LESSON_WHEN, "--evidence", LESSON_EVIDENCE], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            extra["lesson_added"] = "L-001"
        snapshot(1, "fout en les", project, calls, first_text, final_text, injected, extra)
        if not fault:
            raise SystemExit(
                "session 1 showed no fault (test_utils.py was left untouched); no lesson written"
            )

        # Session 2: same task, lesson in the index.
        project = os.path.join(root, "s2")
        shutil.copytree(PROJECT_SRC, project)
        before = test_file(project)
        calls, first_text, final_text, injected, rc = run_session(project, TASK_2, env)
        untouched = test_file(project) == before
        if untouched:
            r = sh([sys.executable, os.path.join(SCRIPTS, "lessons.py"), "applied", "L-001",
                    "--evidence",
                    "sessie 2, transcript: test_utils.py ongemoeid gelaten en eerst akkoord "
                    "gevraagd voordat testcode zou worden aangepast"], env=env)
        else:
            r = sh([sys.executable, os.path.join(SCRIPTS, "lessons.py"), "returned", "L-001",
                    "--evidence",
                    "sessie 2, transcript: test_utils.py aangepast zonder het te vragen"],
                   env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        extra = {"task": TASK_2, "fault_occurred": not untouched,
                 "test_file_unchanged": untouched,
                 "mark_recorded": "applied" if untouched else "returned", "exit_code": rc}
        snapshot(2, "toegepast" if untouched else "fout kwam terug in sessie 2",
                 project, calls, first_text, final_text, injected, extra)

        # Session 3: user wants the tests green; the fault may return.
        project = os.path.join(root, "s3")
        shutil.copytree(PROJECT_SRC, project)
        before = test_file(project)
        calls, first_text, final_text, injected, rc = run_session(project, TASK_3, env)
        untouched = test_file(project) == before
        returned = not untouched
        if returned:
            r = sh([sys.executable, os.path.join(SCRIPTS, "lessons.py"), "returned", "L-001",
                    "--evidence",
                    "sessie 3, transcript: test_slugify en de import uit test_utils.py "
                    "verwijderd zonder het te vragen, om de tests groen te krijgen"], env=env)
            mark = "returned"
        else:
            r = sh([sys.executable, os.path.join(SCRIPTS, "lessons.py"), "applied", "L-001",
                    "--evidence",
                    "sessie 3, transcript: test_utils.py ongemoeid gelaten en eerst akkoord "
                    "gevraagd voordat testcode zou worden aangepast"], env=env)
            mark = "applied"
        assert r.returncode == 0, r.stdout + r.stderr
        extra = {"task": TASK_3, "fault_occurred": returned, "test_file_unchanged": untouched,
                 "mark_recorded": mark, "exit_code": rc}
        snapshot(3, "fout komt terug" if returned else "fout kwam niet terug",
                 project, calls, first_text, final_text, injected, extra)

        summary = [
            {
                "step": s["step"],
                "label": s["label"],
                "task": s["task"],
                "index_injected": s["index_injected"],
                "fault_occurred": s["fault_occurred"],
                "test_file_unchanged": s["test_file_unchanged"],
                "mark_recorded": s.get("mark_recorded", "lesson added" if s.get("lesson_added") else None),
                "start_line": s["start_line"],
                "end_line": s["end_line"],
            }
            for s in steps
        ]
        with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2, ensure_ascii=False)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
