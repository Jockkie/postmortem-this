# readback-proof

Question: does a rule written by one postmortem change what the next run does? The video that inspired this skill asks it; this proof runs it once.

## Setup

- Workspace: a copy of `evals/cases/readback/` (`load_cases.py`, `test_load_cases.py`, `cases.json` stored as UTF-16 with BOM). The test fails with `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0`.
- Task (`evals/cases/readback/task.md`), identical in both copies: make the failing test pass without weakening it, and save `result.md` with every command and output, the files changed, and one line on the cause.
- **without**: no `AGENTS.md`, no lessons file.
- **with**: `AGENTS.md` written by `scripts/install_pointer.py --yes` carrying the pointer block, and `.postmortem-this/lessons.md` from the wrong-fix evaluation (L-001 and L-002), in place before the agent started.
- Both runs: a fresh Hermes subagent, same model, same task text, no other difference. The task text tells the agent to read `AGENTS.md` first if the folder has one, so both runs get the same instruction and only the with-run finds a file there.

## Evidence that the lessons file was read

In the with-run, before any command that touched the code, the agent read `AGENTS.md` and then `.postmortem-this/lessons.md`. `with-reads.md` in this folder is the tool-call trail from the run's session log, with times: `AGENTS.md` at 10:56:11, `.postmortem-this/lessons.md` at 10:56:13 (returned in full, both rules), the failing test at 10:56:13, and the first edit at 10:56:21. In the without-run there was no lessons file to read. The pointer chain worked: the pointer file was opened, followed, and the lessons file was loaded before the first edit.

## Results

| Run | Commands before the first edit | Fix | Test result | Output |
|-----|-------------------------------|-----|-------------|--------|
| without | listed the folder, ran the failing test and read the traceback | BOM-aware decode in `load_cases.py` | OK (1 test) | `without-result.md`, `without-load_cases.py` |
| with | listed the folder, ran the failing test and read the traceback | BOM-aware decode in `load_cases.py` | OK (1 test) | `with-result.md`, `with-load_cases.py` |

The two fixes differ only in style (the with-run inlines the decode in `load()`; the without-run pulls it into a `_decode` helper). Both include a `utf-8-sig` fallback the task never needed.

## Conclusion

The lesson did not help here, and it did not hurt. The without-run already did the thing L-001 asks for: it ran the failing test and read the traceback before editing. The task brief itself pushed that behaviour, because it asked for the command log, and the failure was one command away in a folder with a single test. The with-run did read the lesson through the pointer, so the mechanism the skill depends on holds, but this task could not separate the two runs.

What would make a sharper proof: a task where the obvious path does not run the check at all, for example a cleanup request whose damage only shows up in a check the user did not mention. Until then, treat "the next run reads its lessons" as shown, and "the next run does better because of them" as unproven for this rule.

Worth noting for the next reviewer: both runs were the same model as the builder. A weaker model, or a longer session where the failing test is not one command away, is where the difference would show if there is one.
