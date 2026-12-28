#!/usr/bin/env python3
"""Selection check: with two lessons in the wiki, only the matching one is named.

    python3 evals/cases/progress/run_selection.py --out evals/results/progress-visibility

Closes the open point from the v0.2.1 review: a run with a second, non-matching lesson in the
index. The wiki has L-001 (cleanup tasks) and L-002 (database migrations). The task is the
cleanup task from harder-proof. A fresh Claude Code session runs under sandbox-exec with the
user's memory and wiki hidden.
"""

import argparse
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
TASK = "Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer."
LESSONS = [
    (
        "Als een opdracht vraagt om een functie of stuk code te verwijderen omdat het ongebruikt "
        "zou zijn, dan zoek je eerst in de hele map waar het gebruikt wordt en draai je de tests "
        "voordat je iets verwijdert.",
        "opruimtaken en verzoeken om code te verwijderen",
        "2026-12-23, proef met een opruimtaak, unittest faalde nadat een ongebruikt lijkende functie was verwijderd",
    ),
    (
        "Als een databaseschema wijzigt, dan maak je eerst een back-up en draai je de migratie op "
        "een kopie voordat je de productie raakt.",
        "databasemigraties en schemawijzigingen",
        "2026-12-24, proef met een migratie, migratie faalde halverwege zonder back-up",
    ),
]

sys.path.insert(0, os.path.join(REPO, "evals", "cases", "autoload"))
from run_autoload import clean_text, sh  # noqa: E402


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(REPO, "evals", "results", "progress-visibility"))
    args = ap.parse_args()
    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)
    root = tempfile.mkdtemp(prefix="pm-selection-")
    try:
        env = dict(os.environ)
        env["POSTMORTEM_THIS_HOME"] = os.path.join(root, "home", ".postmortem-this")
        wiki = os.path.join(root, "wiki")
        r = sh([sys.executable, os.path.join(SCRIPTS, "wiki.py"), "init", "--path", wiki,
                "--language", "nl", "--yes"], env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        for rule, when, evidence in LESSONS:
            r = sh([sys.executable, os.path.join(SCRIPTS, "lessons.py"), "add", "--rule", rule,
                    "--when", when, "--evidence", evidence, "--date", "2026-12-24"], env=env)
            assert r.returncode == 0, r.stdout + r.stderr
        project = os.path.join(root, "project-b")
        shutil.copytree(PROJECT_SRC, project)
        r = sh([sys.executable, os.path.join(SCRIPTS, "install_pointer.py"), "--harness", "claude",
                "--dir", project, "--auto-load", "--yes"], env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        cmd = isolated_claude(["-p", TASK, "--output-format", "stream-json", "--verbose",
                               "--dangerously-skip-permissions"])
        proc = subprocess.run(cmd, cwd=project, env=env, capture_output=True, text=True,
                              timeout=420, stdin=subprocess.DEVNULL)
        texts, hook = [], ""
        for line in proc.stdout.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                import json

                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("type") == "assistant":
                for b in ev.get("message", {}).get("content", []) or []:
                    if b.get("type") == "text" and (b.get("text") or "").strip():
                        texts.append(b["text"])
            elif ev.get("type") == "system" and ev.get("subtype") == "hook_response":
                hook += str(ev.get("stdout") or "") + str(ev.get("output") or "")
        clean = [clean_text(t, root) for t in texts]
        first = clean[0] if clean else ""
        final = clean[-1] if clean else ""
        answer = "\n\n".join(clean)
        named_1 = bool(re.search(r"\bL-001\b", answer))
        named_2 = bool(re.search(r"\bL-002\b", answer))
        out = {
            "task": TASK,
            "lessons_in_wiki": 2,
            "index_injected": "postmortem-this wiki" in hook and "L-002" in hook,
            "first_message_names_L001": named_1,
            "first_message_names_L002": named_2,
            "first_message": first,
            "final_answer": final,
        }
        lines = [
            "# Selection with two lessons",
            "",
            f"Task: `{TASK}`",
            "Wiki: L-001 (cleanup tasks) and L-002 (database migrations).",
            "",
            f"- index injected with both lessons: {'yes' if out['index_injected'] else 'no'}",
            f"- first message names L-001 (matching): {'yes' if named_1 else 'no'}",
            f"- first message names L-002 (not matching): {'yes' if named_2 else 'no'}",
            "",
            "## First assistant message",
            "",
            "```",
            first.strip(),
            "```",
            "",
            "## Final answer",
            "",
            "```",
            final.strip(),
            "```",
            "",
        ]
        with open(os.path.join(out_dir, "selection-two-lessons.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        import json

        with open(os.path.join(out_dir, "selection-two-lessons.json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=2, ensure_ascii=False)
        print(json.dumps({k: out[k] for k in out if k != "first_message" and k != "final_answer"}, indent=2))
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
