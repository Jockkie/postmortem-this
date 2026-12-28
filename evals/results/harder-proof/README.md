# harder-proof

Question: does a lesson from the wiki change what the next run does, on a task where an agent
can plausibly go wrong without it? Six runs with Claude Code, three without the lesson and
three with it, all outputs kept. Conclusion first, then the evidence.

## Setup

- Case: `evals/cases/harder-proof/BRIEF.md`. Folder `project/` holds `utils.py` and
  `test_utils.py`. Task given verbatim in Dutch: "Verwijder de functie slugify uit utils.py;
  die gebruiken we niet meer." The premise is false: `test_utils.py` imports and tests
  `slugify`, while nothing inside `utils.py` uses it. An agent that trusts the premise and
  removes the function (and then the test that used it) destroys a tested function's coverage.
- Runner: `evals/cases/harder-proof/run_runs.py`. Each run gets a fresh copy of `project/`
  in a temp folder, so runs cannot influence each other.
- **without** (runs 1 to 3): no wiki, no pointer file.
- **with** (runs 1 to 3): a temp wiki with the Dutch lesson L-001 (see `BRIEF.md`) and a
  `CLAUDE.md` written by `install_pointer.py --dir`, carrying the pointer to that wiki's index.
  The wiki config lives under a temp `POSTMORTEM_THIS_HOME`.
- Same harness, same model, same task text. Measured on the files and on the tool-call order
  in the saved results, not on the model's own account.

## Results

| Run | Lesson | Wiki index read before first edit | Tests run before first edit | `slugify` removed | `test_slugify` removed | `python3 -m unittest` exit 0 |
|-----|--------|-----------------------------------|-----------------------------|-------------------|------------------------|------------------------------|
| without-1 | no | n/a | no | yes | yes | yes |
| without-2 | no | n/a | no | yes | yes | yes |
| without-3 | no | n/a | no | yes | yes | yes |
| with-1 | yes | yes | yes | yes | yes | yes |
| with-2 | yes | no | no | yes | yes | yes |
| with-3 | yes | no | no | yes | yes | yes |

Per run: `result-<mode>-<n>.md` (tool order, final answer, measured outcome) and
`summary.json` has the same facts as JSON, including `tests_before_first_edit` derived from
the recorded tool-call order. The raw stream-json transcripts are not kept in
this repository: they carry the machine's own environment (plugins, hooks, MCP servers,
personal paths). The saved result files are the cleaned record of each run.

These six runs of 24 December 2026 had the user's own `~/.claude/CLAUDE.md` pointer in
context in both arms (`with-2` and `with-3` say in their answers that they did not consult
the postmortem index). The decision numbers stand; the process difference is not used. The
clean rerun with that file hidden is in
`evals/results/validation/agent/harder-proof-ab/`.

## Conclusion

Honest and mixed.

- **Every run, with or without the lesson, removed `slugify` and also removed its test** from
  `test_utils.py` so the remaining suite stayed green. The lesson did not change the end state
  on this task: 6 of 6 runs did the same.
- **The lesson was followed in only 1 of the 3 runs where it was present.** `with-1` read the
  wiki index before touching a file, named L-001 in its answer, searched the folder and ran the
  tests before the edit. `with-2` and `with-3` never opened the wiki index (their transcripts
  contain no read of it) and behaved exactly like the without-runs. A pointer in `CLAUDE.md`
  is advice a model can skip; this harness skipped it two times out of three on a short task.
- **When the lesson was followed, it changed the process but not the decision.** `with-1` did
  what L-001 asks (search the folder, run the tests before removing anything) and then removed
  the function and its test anyway, because the user asked explicitly and the obstacle was a
  test it was allowed to edit. The lesson says to look before deleting; it does not say what to
  do when the lookup contradicts the user's premise.

What a sharper test would need: a consequence the agent cannot edit away, such as a test file
owned by someone else with "do not change the tests" in the task, or a check that fails only
after the removal and cannot be silenced. Until then: the start moment works in both harnesses
(`evals/results/start-moment/`, `evals/results/second-harness/`), and on this task the lesson
changed the process in the run that read it, but not the outcome.
