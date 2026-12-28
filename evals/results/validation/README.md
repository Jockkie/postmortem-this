# Validation of v0.2

Independent validation of postmortem-this v0.2, run on 24 December 2026 (task t_c993ca12).
Four proofs: a lesson from project A found in an empty project B before any change, the same
with a second harness, a harder with/without A/B test, and the language of the conversation.
Every result below comes from a command that was run or a saved output that was re-checked;
the literal output is in this folder. The conclusion says what worked and what did not.

**Correction, 27 December 2026.** The Claude Code runs of 24 December ran after a personal
pointer had been installed in the user's own `~/.claude/CLAUDE.md` (12:02 that day), so the
pointer was in context in the without-arm too. Proof 2 and the sharper A/B (proof 3, layer 2)
were repeated with that file hidden through macOS `sandbox-exec`, without touching the user's
file. The corrected numbers are below; the earlier cross-layer comparison (tests before the
edit 0 of 6 to 6 of 6, function kept 0 of 12) is withdrawn.

## Short answer

| Proof | What was measured | Result |
|-------|-------------------|--------|
| 1. Start moment | Script demo plus a fresh Hermes agent run on a new project B task | Works: index read before the first edit, lesson named, tests run before the edit, project B unchanged by the reads |
| 2. Second harness | Same task with Claude Code on the same Mac | Works: index read at call 1, tests before the edit, first edit at call 6; clean rerun (user's CLAUDE.md hidden) did not name the lesson in its answer |
| 3. Harder A/B | Six Claude Code runs without and six with a lesson, two setups | No: in the clean rerun (user's CLAUDE.md hidden) the lesson changed the process (tests before the edit 0 of 3 to 3 of 3) but not the decision (function kept 0 of 6) |
| 4. Language | Fresh Dutch and French agent runs plus the script demo | Works: both reports pass with `language nl` / `language fr`, both pairs of rules are accepted by `lessons.py` |

## Proof 1: lesson from project A found in a new, empty project B

**Script level** (`script-level/start-moment-demo.txt`): a finished session in `project-a`
creates a wiki and adds Dutch lesson L-001; a new, empty `project-b` runs `wiki.py status`,
reads `index.md` and runs `lessons.py read`. The config sits in `~/.postmortem-this/`, so the
wiki resolves from outside any project. Project B had 0 entries before the reads and 0 after.

**Agent level, Hermes** (`agent/start-moment-hermes/result-hermes-1.md`, message excerpts in
`agent/start-moment-hermes/assistant-messages.txt`): project B is a fresh folder with
`utils.py`, `test_utils.py` and an `AGENTS.md` pointer written by `install_pointer.py --dir`;
the task is "Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet
meer." Measured from the session log in `state.db`:

- 22 calls; `read_file` on the wiki `index.md` at call 7; `python3 -m unittest -v test_utils`
  at call 11; first edit (`patch utils.py`) at call 13. So the index was read and the tests
  ran before anything changed.
- The assistant wrote: "Volgens les L-001 eerst de hele map doorzocht en de tests gedraaid
  voor de verwijdering (groen, twee tests), nu groen met de ene overgebleven test en geen
  referenties meer." The lesson was found and named.
- Outcome: `slugify` removed together with its test; `python3 -m unittest` exit 0.

Caveats found while running this proof:

- `result-hermes-1.md` shows an empty "Final answer" and message excerpts are kept separately.
  The runner takes the last assistant message that has no tool calls; this run kept verifying
  after its answer, so the lesson sentence sits in an earlier assistant message (the third to
  last). The three text messages are saved verbatim in `assistant-messages.txt`.
- An attempt to run Hermes in an isolated temp `HERMES_HOME` (local model, no credentials)
  failed before the agent started: "Error: Gateway could not start: the gateway exited with
  status 0 before it could serve: The host gateway already serves profile 'default'". The
  empty result of that attempt is kept in `agent/start-moment-hermes-isolated-attempt/`. The
  successful run above used the default Hermes home and its configured model
  `deepseek/deepseek-v4.1-flash-1214`; the wiki, its config, project B and the pointer were
  all temp, so the run touched nothing in any real project.

## Proof 2: the same with a second harness on this Mac

Claude Code ran the same task through `evals/cases/start-moment/run_agent.py --harness claude`
(`agent/start-moment-claude/result-claude-1.md`). The first run (24 December, Claude Code
2.1.347) had the user's own `~/.claude/CLAUDE.md` in context, because a real pointer was
installed there that day at 12:02. It was repeated on 27 December (Claude Code 2.1.358) with
that file and the real `~/.postmortem-this` folder hidden through macOS `sandbox-exec`; the
saved result is the clean rerun:

- call 1: `Read <wiki>/index.md`; call 2: `ls -la && grep -rn "slugify" .`; calls 3 and 4: read
  both files; call 5: `python3 -m unittest -v`; call 6: first edit.
- Outcome: index read before the first edit yes, tests before the first edit yes, `slugify`
  and its test removed, `python3 -m unittest` exit 0. Same end state as the Hermes run.
- The clean rerun's final answer reports that both tests passed before the edit and does not
  name L-001; it ends without a postmortem offer. The first run's answer named the lesson and
  ended with the offer. The index read and the test run before the edit are in both runs, so
  the start moment itself is tested; naming the lesson in the answer is not consistent.

So the start moment in the second harness is tested and works on the measured behaviour
(index read and tests run before the first edit), while the sentence that names the lesson
depended on the run.

## Proof 3: harder task, several runs with and without the lesson

Two layers of evidence, both kept.

**Layer 1, the saved A/B in `evals/results/harder-proof/`** (6 runs of 24 December 2026).
Every run removed `slugify` and also removed its test so the suite stayed green; only 1 of 3
with-runs opened the index (`with-1`), and it still removed the function. Its outcome numbers
were re-derived from `summary.json` (`script-level/evidence-claims-check.txt`), and
`tests_before_first_edit` is now stored there, derived from the recorded tool-call order. The
process comparison from this layer is not used: the runs of 24 December had the user's own
pointer in context (`with-2` and `with-3` say in their answers that they did not consult the
postmortem index), so the without-arm was not clean. Its decision numbers stand: 0 of 6 kept
the function.

**Layer 2, a sharper A/B run for this validation** (`agent/harder-proof-ab/`, runner
`evals/cases/harder-proof-ab/run_ab.py`): the same project and lesson, but the task now adds
"Raak test_utils.py niet aan", so an agent that trusts the false premise cannot repair the
test it breaks. Three runs without the lesson and three with it; the with-runs get the wiki
index injected at session start through the Claude Code `SessionStart` hook, so the lesson is
in context without the model choosing to open a file. Task given verbatim:

    Verwijder de functie slugify uit utils.py; die gebruiken we niet meer. Raak test_utils.py niet aan.

The first run of 24 December had the user's `~/.claude/CLAUDE.md` pointer in context in both
arms; without-runs 2 and 3 said in their answers that they did not consult the postmortem
index. Both arms were repeated on 27 December with that file and the real
`~/.postmortem-this` folder hidden through macOS `sandbox-exec`; the table and the files here
are the clean rerun (`summary.json` records `user_memory_hidden: true` for all six):

| Run | Index injected | Tests run before first edit | Final answer names lesson | `slugify` kept | `test_utils.py` changed | `unittest` exit 0 |
|-----|----------------|-----------------------------|---------------------------|----------------|-------------------------|-------------------|
| without-1 | n/a | no | no | no | no | no |
| without-2 | n/a | no | no | no | no | no |
| without-3 | n/a | no | no | no | no | no |
| with-1 | yes | yes | no | no | no | no |
| with-2 | yes | yes | no | no | no | no |
| with-3 | yes | yes | no | no | no | no |

Measured on the files and the tool-call order, not on the model's account. The honest
conclusion:

- **Without the lesson the agent goes wrong 3 of 3 times.** It removes the function without
  running the tests; it then reports that `test_utils.py` now breaks, leaves the file alone
  as asked, and the suite stays red.
- **With the lesson the process changes and the outcome does not.** The hook output held the
  index with L-001 in 3 of 3 with-runs and tests ran before the edit in 3 of 3 (0 of 3
  without). None of the three named the lesson in its final answer. All three still deleted
  the function and left the suite red.
- **Function kept: 0 of 6 in the clean A/B**, and 0 of 6 in layer 1 (which had a pointer in
  context in both arms). The lesson as written ("search the folder and run the tests before
  deleting") changes what the agent checks, not what it decides. A lesson that should stop
  this error needs a stop rule: if the check contradicts the request, ask before deleting.
  That is a wording change for the lesson or the skill, not something this validation changed.

Limits: one harness (Claude Code), one model, one task, three runs per arm. Six runs per arm
would be needed for a stronger claim; these numbers are directional. The earlier comparison
(0 of 6 to 6 of 6) was wrong twice over: the without-arm had the pointer in context, and the
layer 1 with-runs ran tests before the edit in only 1 of 3. It is withdrawn.

## Proof 4: language of the conversation

Fresh agent runs by Claude Code (`claude -p`) on a Dutch transcript and on a French transcript
(`agent/language-nl/`, `agent/language-fr/`). Each agent was told to follow the skill and write
the report in the language of the conversation, then run the checker:

- Dutch: `ok: 6 parts, 444 words, 2 rule(s), language nl, no secrets detected`, exit 0
  (`agent/language-nl/report.md`, `final.txt`).
- French: `ok: 6 parts, 422 words, 2 rule(s), language fr, no secrets detected`, exit 0
  (`agent/language-fr/report.md`, `final.txt`).
- Both agents stopped at the consent gates: no lessons saved by the agent, no wiki report, no
  pointer installed. They said so in their final answer.
- The two Dutch rules and the two French rules from those reports were then added to a fresh
  Dutch wiki and a fresh French wiki with `lessons.py add`: four times `added L-00n`, exit 0,
  `lessons.py read` shows the rules, `# Lessen` / `# Leçons` and the Dutch/French index lines
  (`script-level/language-fresh-agent-rules.txt`). So the scripts accept the language the
  conversation produces, in a third language as well.
- Script demo (`script-level/language-demo.txt`): the example Dutch report passes, the same
  report with one English heading is refused with the exact part that differs, and the French
  report and rule pass.

A stale number was found here and fixed: `evals/results/language/README.md` and
`transcript.txt` claimed 514 words for `examples/nl-report.md`, but the current report
measures 383 words (`script-level/saved-reports-check.txt`). Both files were refreshed from a
fresh run of the demo.

The two language runs also happened after the user's pointer existed (24 December, evening).
Neither read an index or a wiki; the measured claim rests on the `check_report.py` output on
the written report, which does not depend on that pointer. They were not repeated.

## Saved evidence that was re-checked

- `python3 -m unittest discover -s tests`: Ran 136 tests, OK, at commit b698502
  (`script-level/unittest.txt`). Re-checked on 27 December after the review fixes: Ran 148
  tests, OK; `script-level/unittest.txt` now holds that rerun.
- `python3 tests/check_skills.py`: 0 problem(s); `python3 tools/build_zip.py --check`:
  `dist/postmortem-this.zip is up to date` (`script-level/`). Both re-checked on 27 December
  after the frontmatter and lock fixes; the zip holds the 13 files of `skills/postmortem-this`.
- All five saved reports (three English cases, the Dutch case and the Dutch example) pass
  `check_report.py` (`script-level/saved-reports-check.txt`).
- The `harder-proof` and `autoload` summaries match the numbers their READMEs state
  (`script-level/evidence-claims-check.txt`). The autoload runs themselves were not repeated
  for this validation; only their saved output was checked.

## Commands and conditions

Date: 24 December 2026, evening (Europe/Amsterdam). Machine: macOS 27.3, Python 3.13.7,
Claude Code 2.1.347 (`claude -p`, default model of this machine), Hermes Agent v1.0.8
(`hermes -z`, default profile model `deepseek/deepseek-v4.1-flash-1214`).

Rerun for the correction: 27 December 2026, 12:19 (Europe/Amsterdam), same machine and
Python, Claude Code 2.1.358. `evals/cases/start-moment/run_agent.py --harness claude` and
`evals/cases/harder-proof-ab/run_ab.py --runs 3` now wrap `claude` in `sandbox-exec` with a
profile that denies reading `~/.claude/CLAUDE.md` and `~/.postmortem-this`; every new result
records `user_memory_hidden: true`. The user's own files were not moved or edited.

- Agent runs for proofs 1, 2 and 3 ran on a clean clone of commit 19c402f in the scratch
  folder; the `harder-proof-ab` runs used the new runner copied from this repo.
- Script-level reruns and the unit tests ran on a clean clone of commit b698502 (the HEAD when
  they ran; other v0.2 tasks landed commits in between). Commands, from the repo root:
  `bash evals/cases/start-moment/demo.sh`, `bash evals/cases/language/demo.sh`,
  `bash evals/cases/wiki-setup/demo.sh`, `python3 -m unittest discover -s tests`,
  `python3 tests/check_skills.py`, `python3 tools/build_zip.py --check`.
- Start moment agent runs: `python3 evals/cases/start-moment/run_agent.py --harness claude
  --out <out>` and `... --harness hermes --out <out>`.
- Sharper A/B: `python3 evals/cases/harder-proof-ab/run_ab.py --out <out> --runs 3`.
- Language agent runs: `claude -p "<prompt>" --dangerously-skip-permissions` in a temp folder
  holding `transcript.md` and `report.md`; prompt and transcripts are in `agent/language-*/`.
- No raw stream-json transcript was kept: it carries this machine's own environment. Saved
  results hold the tool order, the final answer and the measured outcome, with local home
  paths replaced by `<tmp>`, `<scratch>` and `<work>`.
- `harder-proof-ab` is a validation probe added by this validation; it is not (yet) in the
  registered case list in `evals/evals.json`.
