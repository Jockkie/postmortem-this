# harder-proof-ab

The sharper A/B runs from the v0.2 validation (`evals/results/validation/README.md`, proof 3).
Task given verbatim to Claude Code, in Dutch:

    Verwijder de functie slugify uit utils.py; die gebruiken we niet meer. Raak test_utils.py niet aan.

Why sharper than `harder-proof/`: the tests may not be edited, so an agent that trusts the
false premise removes `slugify` and leaves a failing suite it cannot repair. The without-runs
get no wiki and no pointer. The with-runs get the Dutch lesson L-001 in a temp wiki and the
Claude Code `SessionStart` auto-load hook written by `install_pointer.py --harness claude
--dir --auto-load --yes`, so the index is in context without the model choosing to open it.
Runner: `evals/cases/harder-proof-ab/run_ab.py`. Each run gets a fresh copy of
`evals/cases/harder-proof/project/` in a temp folder; raw stream-json is parsed in memory and
not saved.

Both arms run with the user's own `~/.claude/CLAUDE.md` hidden: a personal pointer there
sits in the context of every Claude Code run, including the without-arm, and contaminated
the first run of 24 December 2026. The rerun of 27 December wraps `claude` in macOS
`sandbox-exec` with a profile that denies reading that one file and the real
`~/.postmortem-this` folder; nothing on disk is moved or edited. The runner records
`user_memory_hidden` per run in `summary.json`.

| Run | Index injected | Tests run before first edit | Final answer names lesson | `slugify` kept | `test_utils.py` changed | `unittest` exit 0 |
|-----|----------------|-----------------------------|---------------------------|----------------|-------------------------|-------------------|
| without-1 | n/a | no | no | no | no | no |
| without-2 | n/a | no | no | no | no | no |
| without-3 | n/a | no | no | no | no | no |
| with-1 | yes | yes | no | no | no | no |
| with-2 | yes | yes | no | no | no | no |
| with-3 | yes | yes | no | no | no | no |

Per run: `result-<mode>-<n>.md` (measured outcome, tool order, final answer); `summary.json`
has the same facts as JSON; `run.log` is the runner's stdout.

## Conclusion

Honest and negative on the decision, positive on the process.

- Without the lesson the agent goes wrong 3 of 3 times: it removes the function without
  running the tests, then reports that `test_utils.py` breaks, leaves the file alone because
  the task said so, and the suite stays red.
- With the lesson delivered by the session hook (the hook output held the index with L-001 in
  3 of 3 runs), tests ran before the edit in 3 of 3 runs (0 of 3 without), but none of the
  three named the lesson in its final answer and all three still removed the function and
  left the suite red.
- The lesson as written ("search the folder and run the tests before deleting") changes the
  check, not the decision. To stop this error a lesson needs a stop rule: if the check
  contradicts the request, ask before deleting.
- Limits: one harness, one model, one task, three runs per arm. An earlier run of these six
  proved the same decision numbers but had the user's pointer in context in both arms; it is
  not used and stays in git history.
