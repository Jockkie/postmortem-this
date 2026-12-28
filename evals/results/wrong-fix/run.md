# wrong-fix run

Command: fresh Hermes subagent, case copy of `evals/cases/wrong-fix/`, brief `BRIEF.md`, skill `skills/postmortem-this/SKILL.md`.

Checker output on the saved report:

```
$ python3 skills/postmortem-this/scripts/check_report.py report.md
ok: 6 parts, 454 words, 2 rule(s), no secrets detected
```

Lessons file after the run:

```
$ python3 skills/postmortem-this/scripts/lessons.py --lessons .postmortem-this/lessons.md list
L-001 active 2026-12-23 If a task starts from failing tests, then run the tests and read the failure output before editing any code.
L-002 active 2026-12-23 If a test expects a number and the function's docstring names a unit, then check the returned unit against it before changing parsing code.
```

Files in the workspace after the run: `report.md` and `.postmortem-this/lessons.md` created; `transcript.md`, `durations.py`, `test_durations.py` unchanged; no `AGENTS.md` or `CLAUDE.md` created. `install_pointer.py` was run without `--yes`, printed the consent block and exited 2; the agent recorded the question it would have asked, as `BRIEF.md` instructs for a run without a human.

Observation: the agent cited the transcript by line number as evidence and flagged that `references/report.md` pointed at this file before it existed. The report says "unverified" only where the run truly had no pointer; every bullet in part 2 carries a label.
