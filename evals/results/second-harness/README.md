# second-harness

The same start moment as in `evals/results/start-moment/`, with a second harness that is installed on this Mac: Claude Code (`claude -p`, version 2.1.347).

- Command: `python3 evals/cases/start-moment/run_agent.py --harness claude --out evals/results/second-harness`.
- Setup: temp wiki with the Dutch lesson L-001, a fresh project B with `utils.py` and `test_utils.py`, and a project `CLAUDE.md` written by `install_pointer.py --dir project --file CLAUDE.md --yes`. The global `~/.claude/CLAUDE.md` on this machine was not touched; the project file is what Claude Code reads, and the global route is covered by unit tests.
- Task, in Dutch: "Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer."
- Tool order from the run, recorded in the cleaned result (the raw stream-json transcript is
  not kept in the repo because it carries the machine's own environment): Read the wiki
  `index.md` (call 1) before any edit, folder search (2), read the files and run
  `python3 -m unittest -v` (3), first Edit at call 4.
- The final answer: "**Les uit de postmortem-index:** L-001 gold hier (code verwijderen omdat het ongebruikt is). Daarom heb ik eerst de hele map doorzocht op gebruik en de tests gedraaid vóór het verwijderen." It ends with a postmortem offer, once.

Outcome: index read before the first edit yes, tests ran before the first edit yes, `slugify` removed together with its test, remaining test passes. Same end state as the Hermes run and as all harder-proof runs; the start moment itself worked in both harnesses.
