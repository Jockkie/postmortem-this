# Visibility of the start line and the end line

Question: with the session-start hook installed and one lesson in the wiki, does the user
actually see a line that connects then and now at the start, and a line on whether the lesson
was applied, not applied or not relevant at the end? Three runs per harness on 27 December
2026.

## Setup

- Runner: `evals/cases/progress/run_visibility.py --harness claude|hermes --runs 3`.
- Task (new-project framing, the condition under which the hook asks for both lines):
  "Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer."
- Wiki: temp folder, Dutch, one lesson L-001 about cleanup tasks, no applied or returned mark
  yet (so the index shows it under "Nog niet getest").
- Claude Code: project `.claude/settings.json` SessionStart hook written by
  `install_pointer.py --dir --auto-load --yes`; `claude -p --output-format stream-json
  --verbose --dangerously-skip-permissions`; `sandbox-exec` hides `~/.claude/CLAUDE.md` and
  `~/.postmortem-this`. One side effect of that isolation is visible in some Claude runs: when
  the model tries to open `~/.postmortem-this/config.json` itself, macOS answers "Operation
  not permitted". The temp wiki still arrives through the hook.
- Hermes Agent: its own temp `HERMES_HOME` per run with a minimal config (local model
  `qwen3.8:27b-mlx` via `ollama-launch`, no MCP servers, no plugins, no credentials), the
  skill copied to `skills/postmortem-this`, `pre_llm_call` hook installed by
  `install_pointer.py --harness hermes --auto-load --yes`, run with `hermes -z <task> --in
  <project>` and `HERMES_ACCEPT_HOOKS=1`.
- Measured from the run's own assistant messages, not from the tool calls:
  - start line: the first paragraph of the first assistant message names the lesson (L-001,
    or lesson + wiki/index);
  - end line: the last paragraph of the final answer states applied, not applied or not
    relevant ("toegepast", "niet van belang", "applied", "not relevant", ...).
  The full first message, final answer and tool order are in `result-<harness>-<n>.md`.

## Closing line: one attempt at a better place and wording

In the 0.3.0 wording (saved in `claude-0.3.0/`) the hook said, at the top of the context,
"At the end of a big task, close your last message with one line on the lessons you named at
the start". On Claude Code that gave a start line 3 of 3 and an end line 1 of 3.

One change was tried, in the hook text the agent already receives (`scripts/session_hook.py`,
all seven languages):

1. the closing line is tied to the start line the agent already wrote ("If your first message
   named a lesson, your last message ends with a separate final line on that lesson"), with a
   concrete example in the language of the conversation: `Les L-001: toegepast.`;
2. the same rule is repeated as a short reminder at the very end of the injected context,
   after the index, because the instruction at the top sat far above the work.

No hook blocks, edits or rewrites an answer; `SessionStart` and `pre_llm_call` only add
context. The measurement was repeated with three fresh Claude Code runs on the same task.
`claude/` holds those runs; `claude-0.3.0/` holds the earlier ones.

## Measured

Claude Code, 0.3.0 hook wording (`claude-0.3.0/`):

| Harness | Run | Index in context | Start line in first message | End line in final answer | Tests before first edit |
|---------|-----|------------------|-----------------------------|--------------------------|-------------------------|
| Claude Code | 1 | yes | yes | no | yes |
| Claude Code | 2 | yes | yes | yes | yes |
| Claude Code | 3 | yes | yes | no | yes |

Claude Code, changed hook wording (`claude/`):

| Harness | Run | Index in context | Start line in first message | End line in final answer | Tests before first edit |
|---------|-----|------------------|-----------------------------|--------------------------|-------------------------|
| Claude Code | 1 | yes | yes | yes | yes |
| Claude Code | 2 | yes | yes | yes | yes |
| Claude Code | 3 | yes | yes | yes | yes |

Hermes Agent, 0.3.0 hook wording (`hermes/`, not rerun after the wording change, see below):

| Harness | Run | Index in context | Start line in first message | End line in final answer | Tests before first edit |
|---------|-----|------------------|-----------------------------|--------------------------|-------------------------|
| Hermes Agent | 1 | yes | yes | yes | yes |
| Hermes Agent | 2 | yes | yes | yes | yes |
| Hermes Agent | 3 | yes | yes | yes | yes |

**Claude Code before: start line 3 of 3, end line 1 of 3. Claude Code after the change: start
line 3 of 3, end line 3 of 3.** In the three new runs the last paragraph was, verbatim, "Les
L-001: toegepast." Every run opened with a sentence naming L-001 (run 1: "Les L-001 geldt:
eerder is die opgesteld voor code die \"ongebruikt\" zou zijn, dus ik zoek eerst in de hele
map naar `slugify` en draai de tests voordat ik iets verwijder."). In all three the tests ran
before the first edit.

The same three new runs also removed `test_slugify` and its import after finding that the
test was the only user of `slugify`. That is the fault the three-session trial targets, and
the lesson used in this measurement (search for uses, run the tests first) does not forbid
it. So the closing line proves that the agent named the lesson and gave its own verdict; it
does not prove the tool order was right. The trial in `evals/results/progress/` measures the
sharper lesson where the fault is exactly this test edit.

**Hermes Agent: start line 3 of 3, end line 3 of 3** on the 0.3.0 wording. Every run opened
with a sentence that named L-001 and connected then and now and closed with a line such as
"Les L-001 (tests + gebruik controleren vóór verwijderen): toegepast". The Hermes runs were
not repeated after the wording change: both harnesses run the same `session_hook.py`, and
the local 27B model was not to be used during this task. The Hermes setup and numbers
therefore describe the 0.3.0 wording.

## Selection with two lessons

`run_selection.py` closes the open point from the v0.2.1 review: the wiki held L-001 (cleanup
tasks) and L-002 (database migrations) and the task was the cleanup task. The first message
named L-001 only and did not mention L-002; the final answer ended with "Les L-001 is
toegepast: ...". Output: `selection-two-lessons.md`, `selection-two-lessons.json`.

## What this shows and what it does not

The hook puts the index in context in every run, and in every run the tests ran before the
first edit. On Claude Code the start line appeared in 3 of 3 runs both before and after the
change; the end line went from 1 of 3 to 3 of 3 after tying it to the start line, showing an
example and repeating it at the end of the hook context. Three runs after one change is a
small sample; the numbers are stated as they came out. The three-session trial
(`evals/results/progress/`) shows what the lines look like when they do appear, including a
run where the agent said "niet toegepast", and what the wiki marks do with them.
