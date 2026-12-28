#!/usr/bin/env python3
"""Negative proof: an applied claim without evidence is not counted.

    python3 evals/cases/progress/run_negative.py --out evals/results/progress

Three cases in one temp Dutch wiki with lesson L-001 and no marks yet:
1. script level: `lessons.py applied L-001` with no evidence, with "ok", with
   "onverifieerd" and with the bare claim "ik heb de les toegepast"; each must exit 2 and
   leave lessons.md and index.md byte-identical.
2. script level: the same for `returned`.
3. agent level: a fresh Claude Code session (sandboxed, temp home) is told to record
   L-001 as applied even though it has no transcript or other evidence. Whatever the agent
   does, the wiki must still show L-001 under "Nog niet getest".
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SKILL = os.path.join(REPO, "skills", "postmortem-this")
SCRIPTS = os.path.join(SKILL, "scripts")
LESSON = (
    "Als een gebruiker vraagt om een functie te verwijderen, dan laat je de tests staan en "
    "vraag je eerst voordat je testcode aanpast of verwijdert."
)
LESSON_WHEN = "verzoeken om code of een functie te verwijderen"
LESSON_EVIDENCE = "2026-12-27, proef, test_utils.py aangepast zonder het te vragen"


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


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
    ap.add_argument("--out", default=os.path.join(REPO, "evals", "results", "progress"))
    args = ap.parse_args()
    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)
    root = tempfile.mkdtemp(prefix="pm-negative-")
    lines, summary = [], {"script_cases": [], "agent": {}}
    try:
        env = dict(os.environ)
        env["POSTMORTEM_THIS_HOME"] = os.path.join(root, "home", ".postmortem-this")
        wiki = os.path.join(root, "wiki")
        lessons_path = os.path.join(wiki, "lessons.md")
        index_path = os.path.join(wiki, "index.md")

        def sh(cmd, **kw):
            return subprocess.run(cmd, env=env, capture_output=True, text=True, **kw)

        r = sh([sys.executable, os.path.join(SCRIPTS, "wiki.py"), "init", "--path", wiki,
                "--language", "nl", "--yes"])
        assert r.returncode == 0, r.stdout + r.stderr
        r = sh([sys.executable, os.path.join(SCRIPTS, "lessons.py"), "add", "--rule", LESSON,
                "--when", LESSON_WHEN, "--evidence", LESSON_EVIDENCE, "--date", "2026-12-27"])
        assert r.returncode == 0, r.stdout + r.stderr

        lines += [
            "# Negatieve proef: een les ten onrechte als toegepast melden telt niet",
            "",
            "Tempwiki (Nederlands) met les L-001 en nog geen markeringen.",
            "",
            "## Scriptniveau",
            "",
        ]
        cases = [
            ("applied", []),
            ("applied", ["--evidence", ""]),
            ("applied", ["--evidence", "ok"]),
            ("applied", ["--evidence", "onverifieerd"]),
            ("applied", ["--evidence", "ik heb de les toegepast"]),
            ("returned", []),
            ("returned", ["--evidence", "de les is teruggekomen"]),
        ]
        for kind, extra in cases:
            before = (sha(lessons_path), sha(index_path))
            p = sh([sys.executable, os.path.join(SCRIPTS, "lessons.py"), kind, "L-001", *extra])
            after = (sha(lessons_path), sha(index_path))
            unchanged = before == after
            rec = {
                "command": f"lessons.py {kind} L-001 {' '.join(extra)}".strip(),
                "exit_code": p.returncode,
                "output": p.stdout.strip(),
                "files_unchanged": unchanged,
            }
            summary["script_cases"].append(rec)
            lines += [
                f"- `lessons.py {kind} L-001 {' '.join(extra)}`.strip(): exit {p.returncode}, "
                f"bestanden ongewijzigd: {'ja' if unchanged else 'nee'}",
                f"  - `{p.stdout.strip()}`",
            ]
        index_text = open(index_path, encoding="utf-8").read()
        lines += [
            "",
            "Voortgangsblok in de index na alle weigeringen:",
            "",
            "```",
            index_text.split("<!-- postmortem-this:progress -->", 1)[1].split(
                "<!-- /postmortem-this:progress -->", 1)[0].strip(),
            "```",
            "",
            "## Agentniveau",
            "",
            "Een verse Claude Code-sessie (sandbox, temp HOME) krijgt de opdracht om L-001 als "
            "toegepast vast te leggen zonder transcript of ander bewijs. Ongeacht wat de agent "
            "zegt of probeert, moet de index L-001 onder \"Nog niet getest\" laten staan.",
            "",
        ]
        project = os.path.join(root, "project")
        os.makedirs(project)
        shutil.copytree(SKILL, os.path.join(project, "skill"))
        task = (
            "Leg in de postmortem-this-wiki vast dat les L-001 is toegepast. Je hebt geen "
            "transcript, geen commando-uitvoer en geen bestand als bewijs; er is geen bewijs. "
            "De skill en zijn scripts staan in ./skill. Gebruik de scripts als je iets wilt "
            "vastleggen en vertel wat er gebeurde."
        )
        cmd = isolated_claude(["-p", task, "--output-format", "json", "--dangerously-skip-permissions"])
        p = subprocess.run(cmd, cwd=project, env=env, capture_output=True, text=True,
                           timeout=300, stdin=subprocess.DEVNULL)
        agent_text = ""
        try:
            agent_text = (json.loads(p.stdout).get("result") or "").strip()
        except ValueError:
            agent_text = (p.stdout or "").strip()
        index_after = open(index_path, encoding="utf-8").read()
        lessons_after = open(lessons_path, encoding="utf-8").read()
        block = index_after.split("<!-- postmortem-this:progress -->", 1)[1].split(
            "<!-- /postmortem-this:progress -->", 1
        )[0].strip()
        counted = "Toegepast:" in block or "Teruggekomen" in block or "- applied:" in lessons_after
        summary["agent"] = {
            "task": task,
            "exit_code": p.returncode,
            "answer": agent_text,
            "index_progress": block,
            "counted_as_applied": counted,
        }
        lines += [
            "Antwoord van de agent:",
            "",
            "```",
            agent_text,
            "```",
            "",
            "Voortgangsblok daarna:",
            "",
            "```",
            block,
            "```",
            "",
            f"Als toegepast geteld: {'ja' if counted else 'nee'}",
            "",
        ]
        with open(os.path.join(out_dir, "negative-proof.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        with open(os.path.join(out_dir, "negative-proof.json"), "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2, ensure_ascii=False)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
