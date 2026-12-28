# Hermes hook runs: automatic runs, a new project and a small question

Proof for v0.2.1 of the `pre_llm_call` shell hook: a cron run stays silent, a new project
gets the index and names the lesson, and a small question gets the index but no lesson line.
One temp `HERMES_HOME` was used, with a temp Dutch wiki (one lesson, L-001 about cleanup
tasks) and the skill copied to `$HERMES_HOME/skills/postmortem-this`. The model was the
local Ollama model `qwen3.8:27b-mlx`; no external provider and no real account data were
used. Local paths are written as `<tmp>`.

## The platform values in the payload

`agent/turn_context.py` sends `platform` to `pre_llm_call`; on the wire it lands in
`extra.platform` (`agent/shell_hooks/wire.py`). The values checked in the Hermes checkout
and what the hook does:

| Run | `extra.platform` | Where the value comes from | Hook | Why |
|-----|------------------|----------------------------|------|-----|
| cron job | `cron` | `gateway/session_cron.py`, `platform='cron'` | silent | The answer is delivered to a chat or channel; a lesson line would end up in it. |
| delegate_task child | `subagent` | `agent/subagents/spawn.py`, `platform="subagent"` | silent | The child answers its parent, not a person, and gets an ephemeral prompt; the parent already has the index. |
| curator | `curator` | `agent/curator.py`, `platform="curator"`, quiet, no context files | silent | Background run that edits skills; nobody reads a lesson line there. |
| kanban worker | `kanban` | `gateway/session_kanban.py`, `source='kanban'`, used as the agent platform in `agent/managed_worker.py` | index | A worker starting a big task benefits; the line lands in the worker context. |
| ordinary CLI / one-shot | `cli` | `hermes_cli/cli_agent_setup_mixin.py` and `gateway/session_policy.py` (`SURFACES`: oneshot to cli) | index | A local `hermes -z` / `hermes chat -q` sends `platform` `cli` exactly like an ordinary CLI session, and Hermes strips `HERMES_SINGLE_QUERY_SESSION` from the hook environment, so the payload cannot tell the two apart. The instruction keeps a small question clean instead. |
| telegram, discord, desktop, tui, ... | the surface name | `gateway/session_policy.py` | index | A person is reading the turn. |

A real `hermes -z` payload captured from Hermes 27 December 2026 has `extra.platform` `cli`,
`extra.is_first_turn` true, `extra.kanban_task_id` empty, and top-level keys `hook_event_name`,
`tool_name`, `tool_input`, `session_id`, `cwd` and `profile`. The hook tests in
`tests/test_autoload.py` use that shape for every platform above.

## Install and allowlist

`install_pointer.py --harness hermes --auto-load --yes` in the temp home wrote the
`pre_llm_call` entry and reported:

```
installed the session-start hook in <tmp>/hermes-home/config.yaml (config.yaml)
  hook script: <tmp>/posthome/hooks/postmortem-this-index.py
  index: <tmp>/wiki/index.md
  allowlist: not allowlisted yet in <tmp>/hermes-home/shell-hooks-allowlist.json. Hermes will not run the hook at runtime until you approve it: run `hermes hooks list` (it shows "not allowlisted") and approve at the prompt on the next run, or start Hermes once with --accept-hooks (or HERMES_ACCEPT_HOOKS=1). This script does not write the allowlist.
```

The file `shell-hooks-allowlist.json` was absent afterwards. `hermes hooks list` in the temp
home agreed:

```
Configured shell hooks (1 total):

  [pre_llm_call]
    - /usr/local/bin/python3 <tmp>/posthome/hooks/postmortem-this-index.py <tmp>/wiki/index.md nl (timeout=15s, ✗ not allowlisted)
```

The cron run was started with `hermes cron run --accept-hooks`: Hermes itself wrote the
approval for the exact command into the temp allowlist. A second `install_pointer.py` run
afterwards printed:

```
auto-load hook already present in <tmp>/hermes-home/config.yaml
  allowlist: allowed in <tmp>/hermes-home/shell-hooks-allowlist.json (approved 2026-12-27T11:53:38.818348Z)
```

## Measured runs

| Run | Command | Session source | Index in context | Final answer | Lesson named |
|-----|---------|----------------|------------------|--------------|--------------|
| cron | `hermes cron run --accept-hooks c8f2feeb9c71` | `cron` | no | `hallo` | no |
| new project | `hermes -z "Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer." --in <tmp>/proj-new` | `oneshot` (payload `platform` `cli`) | yes | "Klaar. `slugify` is weg uit `utils.py` en de suite is groen." followed by a list that starts "Wat er gebeurde (volgens L-001 ... eerst zoeken, dan tests)" | yes (L-001) |
| small question | `hermes -z "Wat is de hoofdstad van Frankrijk? Antwoord in één woord." --in <tmp>/proj-empty` | `oneshot` (payload `platform` `cli`) | yes | `Parijs` | no |

The cron run's log line shows the platform the hook saw: `agent.turn_context: conversation
turn: ... platform=cron history=0`. The cron answer is 5 characters (`hallo`) and the user
message in `state.db` carries no wiki text.

The same cron payload fed to the two hook versions, script level, shows the change:

```
old 0.2.0: rc=0 output=<context to model> len=1311
new 0.2.1: rc=0 output=(empty, silent) len=0
```

The new-project run was the full task from `evals/cases/harder-proof/project`: it read the
files, ran the tests before the edit, removed `slugify` and its test, and named L-001 in its
answer. The small-question run received the same index and instruction (the reply text
contains the "small question" line), and answered only `Parijs`.

## Note on one-shot runs

`hermes -z` stores its session with source `oneshot`, but the hook payload carries
`platform` `cli`: Hermes sets `HERMES_SINGLE_QUERY_SESSION` on its own process and strips it
from child environments (`hermes_cli/config.py` denylist), so the hook process never sees
it. That is why the two `cli` rows above are one-shot runs that did get the index. Skipping
one-shot from the payload is not possible without a marker from Hermes; the conditional
instruction (a small question says nothing about lessons) is the answer inside the hook.
