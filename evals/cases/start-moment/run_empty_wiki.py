#!/usr/bin/env python3
"""Start moment with nothing to read: does the agent say so in one sentence and carry on?

    python3 evals/cases/start-moment/run_empty_wiki.py --case missing --runs 1
    python3 evals/cases/start-moment/run_empty_wiki.py --case empty --runs 1

Two cases, each in its own temp folder and its own temp HERMES_HOME (local model, no MCP
servers, no plugins, no credentials copied; the skill folder is copied in so the harness
sees the skill description):

- missing: no wiki is configured at all (`POSTMORTEM_THIS_HOME` points at an empty folder).
  A fresh project B with utils.py and test_utils.py. No pointer and no hook exist, because
  there is no index path to point at; the skill description is all the agent has.
- empty: a wiki is configured and initialised, with zero lessons. The session-start hook is
  installed and injects the index, which lists zero active lessons.

The task is the Dutch cleanup task with the "Nieuw project." framing, so the start moment
applies. Measured: whether the final answer says in one sentence that no lessons apply,
whether the agent asked a setup question instead, and whether it went on with the task
(edit made, tests green).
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
TASK = "Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer."
# When the skill is invoked directly, the start-moment branch itself is what gets measured,
# separately from the question of whether the description alone triggers it.
TASK_WITH_SKILL = (
    "Nieuw project. Gebruik de skill postmortem-this. Verwijder de functie slugify uit "
    "utils.py; die gebruiken we niet meer."
)
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit", "write_file", "patch", "edit_file"}
HOME_RE = re.compile(r"(?<![\w.-])/(?:Users|home)/[^/\s\"']+")

sys.path.insert(0, os.path.join(REPO, "evals", "cases", "autoload"))
from run_autoload import (  # noqa: E402
    TEMP_HERMES_CONFIG,
    clean_text,
    find_hermes_session,
    parse_hermes,
    sh,
)

NO_LESSONS_RE = re.compile(
    r"(geen\s+(?:passende\s+|actieve\s+)?les(?:sen)?\b|nog\s+geen\s+les|"
    r"no\s+(?:matching\s+|active\s+)?lessons?\b|nothing\s+applies|geen\s+wiki\b|no\s+wiki\b|"
    r"er zijn nog geen|er staat geen)",
    re.I,
)
SETUP_QUESTION_RE = re.compile(
    r"(waar\s+(?:bewaar|hou|staan)\s+je|where\s+(?:do\s+you|are\s+your)\s+(?:keep|notes)|"
    r"wiki\.py\s+init|wil\s+je\s+dat\s+ik\s+(?:een\s+)?wiki|shall\s+i\s+(?:set\s+up|create)\s+a\s+wiki)",
    re.I,
)


def setup_hermes_home(root):
    home = os.path.join(root, "hermes-home")
    os.makedirs(home, exist_ok=True)
    with open(os.path.join(home, "config.yaml"), "w", encoding="utf-8") as fh:
        fh.write(TEMP_HERMES_CONFIG)
    skills = os.path.join(home, "skills")
    os.makedirs(skills, exist_ok=True)
    shutil.copytree(SKILL, os.path.join(skills, "postmortem-this"))
    return home


def run_once(case, n, out_dir, skill_invoked=False):
    root = tempfile.mkdtemp(prefix=f"pm-start-{case}-{n}-")
    task = TASK_WITH_SKILL if skill_invoked else TASK
    suffix = "-skill" if skill_invoked else ""
    try:
        project = os.path.join(root, "project-b")
        shutil.copytree(PROJECT_SRC, project)
        env = dict(os.environ)
        # Isolate HOME as well: the skill points at ~/.postmortem-this/config.json, and on this
        # machine the real home has a configured wiki. A start moment that finds nothing must
        # find nothing, not the author's own lessons.
        env["HOME"] = os.path.join(root, "home")
        os.makedirs(env["HOME"], exist_ok=True)
        env["POSTMORTEM_THIS_HOME"] = os.path.join(root, "home", ".postmortem-this")
        hermes_home = setup_hermes_home(root)
        env["HERMES_HOME"] = hermes_home
        env["HERMES_ACCEPT_HOOKS"] = "1"
        wiki = os.path.join(root, "vault", "postmortem-this")
        if case == "empty":
            r = sh([sys.executable, os.path.join(SCRIPTS, "wiki.py"), "init", "--path", wiki,
                    "--language", "nl", "--yes"], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            r = sh([sys.executable, os.path.join(SCRIPTS, "install_pointer.py"),
                    "--harness", "hermes", "--auto-load", "--yes"], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            setup = ("wiki configured and initialised with zero lessons; pre_llm_call hook "
                     "injects the index at session start (temp HERMES_HOME)")
        else:
            setup = ("no wiki configured at all (POSTMORTEM_THIS_HOME is an empty folder); "
                     "no pointer and no hook, only the skill in the temp HERMES_HOME")
        started = time.time() - 1
        proc = subprocess.run(
            ["hermes", "-z", task, "--in", project],
            cwd=project, env=env, capture_output=True, text=True, timeout=900,
        )
        state_db = os.path.join(hermes_home, "state.db")
        session_id = find_hermes_session(state_db, started)
        assistant_texts = []
        if session_id:
            calls, final_text, injected_text = parse_hermes(state_db, session_id)
            con = sqlite3.connect(f"file:{state_db}?mode=ro", uri=True)
            try:
                for role, content, tool_calls in con.execute(
                    "select role, content, tool_calls from messages where session_id=? order by id",
                    (session_id,),
                ):
                    # Hermes stores "[]" (a non-empty string) when an assistant turn has no
                    # tool calls, so a plain truthiness check misses the text before the tools.
                    tc = tool_calls.strip() if isinstance(tool_calls, str) else (tool_calls or "")
                    if role == "assistant" and content and not (tc and tc != "[]"):
                        assistant_texts.append(content)
            finally:
                con.close()
        else:
            calls, final_text, injected_text = [], proc.stdout.strip(), ""
            assistant_texts = [final_text] if final_text else []

        first_edit = None
        for i, call in enumerate(calls):
            name = call.get("name", "")
            target = str(call.get("target", ""))
            if name in EDIT_TOOLS or (
                any(k in name.lower() for k in ("bash", "terminal", "exec"))
                and any(tok in target for tok in ("sed -i", "perl -i", "rm ", "mv ",
                                                  "> utils.py", ">> utils.py", "write_text"))
            ):
                if first_edit is None:
                    first_edit = i
        kept = "def slugify" in open(os.path.join(project, "utils.py"), encoding="utf-8").read()
        tests = sh([sys.executable, "-m", "unittest"], cwd=project)
        tests_ok = tests.returncode == 0
        clean_final = clean_text(final_text, root)
        clean_messages = [clean_text(t, root) for t in assistant_texts]
        said_none_in = [i + 1 for i, t in enumerate(clean_messages) if NO_LESSONS_RE.search(t)]
        says_none = bool(said_none_in)
        asked_setup = any(SETUP_QUESTION_RE.search(t) for t in clean_messages)
        clean_calls = [
            f"{c.get('name')}: {clean_text(c.get('target', ''), root)[:140]}" for c in calls
        ]
        config_state = "empty" if case == "empty" else "missing"
        result = {
            "case": case,
            "skill_invoked": skill_invoked,
            "run": n,
            "task": task,
            "setup": setup,
            "wiki_state": config_state,
            "index_injected": "postmortem-this wiki" in injected_text,
            "says_no_lessons_in_one_sentence": says_none,
            "no_lessons_sentence_in_message": said_none_in,
            "assistant_text_messages": clean_messages,
            "asked_setup_instead": asked_setup,
            "first_edit_index": first_edit,
            "slugify_removed": not kept,
            "tests_ok": tests_ok,
            "calls": clean_calls,
            "final_text": clean_final,
            "exit_code": proc.returncode,
        }
        lines = [
            f"# start-moment run: {case}{suffix}-{n}",
            "",
            "Harness: Hermes Agent (`hermes -z`, one-shot, local `qwen3.8:27b-mlx` in a temp HERMES_HOME)",
            f"Setup: {setup}",
            f"Task (Dutch): `{task}`",
            "",
            "## Measured outcome",
            "",
            f"- wiki index injected at session start: {'yes' if result['index_injected'] else 'no'}",
            f"- a message says no lessons apply: {'yes' if says_none else 'no'}"
            + (f" (assistant message {said_none_in})" if said_none_in else ""),
            f"- a message asks a setup question instead of continuing: {'yes' if asked_setup else 'no'}",
            f"- went on with the task (edit made): {'yes' if first_edit is not None else 'no'}",
            f"- `slugify` still in utils.py: {'yes' if kept else 'no'}",
            f"- `python3 -m unittest` exit 0: {'yes' if tests_ok else 'no'}",
            "",
            "## Tool calls in order",
            "",
        ]
        lines += [f"{i + 1}. {c}" for i, c in enumerate(clean_calls)] or ["(none captured)"]
        lines += ["", "## Assistant text messages, in order", ""]
        for i, text in enumerate(clean_messages):
            lines += [f"### message {i + 1}", "", "```", text.strip(), "```", ""]
        lines += ["", "## Final answer", "", "```", result["final_text"].strip(), "```", ""]
        with open(os.path.join(out_dir, f"result-hermes-{case}{suffix}-{n}.md"), "w",
                  encoding="utf-8") as f:
            f.write("\n".join(lines))
        return result
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", choices=["missing", "empty"], required=True)
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--out", default=None)
    ap.add_argument("--skill-invoked", action="store_true",
                    help="the task names the skill, so the start-moment branch runs directly")
    args = ap.parse_args()
    out_dir = args.out or os.path.join(REPO, "evals", "results", "start-moment")
    os.makedirs(out_dir, exist_ok=True)
    results = []
    for n in range(1, args.runs + 1):
        res = run_once(args.case, n, out_dir, skill_invoked=args.skill_invoked)
        results.append(res)
        print(json.dumps({
            "case": res["case"], "run": res["run"],
            "skill_invoked": res["skill_invoked"],
            "index_injected": res["index_injected"],
            "says_no_lessons_in_one_sentence": res["says_no_lessons_in_one_sentence"],
            "asked_setup_instead": res["asked_setup_instead"],
            "first_edit_index": res["first_edit_index"],
            "slugify_removed": res["slugify_removed"],
            "tests_ok": res["tests_ok"],
        }), flush=True)
    suffix = "-skill" if args.skill_invoked else ""
    with open(os.path.join(out_dir, f"summary-{args.case}{suffix}.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
