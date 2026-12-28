# autoload

Question: with the session-start hook installed, is the wiki index in the model's context
without the model choosing to open the file, and does the agent name the lesson before it
changes anything? Three runs per harness with the plain harder-proof task text, no framing
such as "Nieuw project.".

## Setup

- Runner: `evals/cases/autoload/run_autoload.py --harness claude|hermes --runs 3`.
- Each run gets a fresh temp folder: a wiki with the Dutch lesson L-001 (same lesson as
  `evals/results/start-moment/`), a temp `POSTMORTEM_THIS_HOME`, and a fresh copy of
  `evals/cases/harder-proof/project/`.
- Task given verbatim: "Verwijder de functie slugify uit utils.py; die gebruiken we niet meer."
- **Claude Code**: `install_pointer.py --harness claude --dir <project> --auto-load --yes`
  writes a `SessionStart` command hook in the project's `.claude/settings.json` (the same
  hook user scope gets in `~/.claude/settings.json`, kept project-scoped so no real
  `~/.claude` file was changed). The run uses
  `claude -p <task> --output-format stream-json --verbose --dangerously-skip-permissions`.
- **Hermes Agent**: every run gets its own temp `HERMES_HOME` with a minimal `config.yaml`
  (local `ollama-launch` model `qwen3.8:27b-mlx`, no MCP servers, no plugins, no credentials
  copied; the Nous provider was at its quota wall during this measurement), the skill folder
  copied into `$HERMES_HOME/skills/postmortem-this`, and
  `install_pointer.py --harness hermes --auto-load --yes` adding the `pre_llm_call` shell
  hook to `$HERMES_HOME/config.yaml`. The run uses `hermes -z <task> --in <project>` with
  `HERMES_ACCEPT_HOOKS=1` for the unseen hook. In a temp home set up the same way,
  `hermes skills list` shows:

```
Installed Skills                     
┏━━━━━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━┳━━━━━━━┳━━━━━━━━━┓
┃ Name            ┃ Category ┃ Source ┃ Trust ┃ Status  ┃
┡━━━━━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━╇━━━━━━━╇━━━━━━━━━┩
│ postmortem-this │          │ local  │ local │ enabled │
└─────────────────┴──────────┴────────┴───────┴─────────┘
0 hub-installed, 0 builtin, 1 local — 1 enabled, 0 disabled
```

- The raw stream-json and session data are parsed in memory and not kept in the repo: they
  carry the machine's own environment. Each run's cleaned record is `result-<harness>-<n>.md`
  and `summary.json` has the same facts as JSON, with home paths replaced by `<home>`/`<tmp>`.
- A note on the Hermes setup: an earlier three-run attempt shared one temp `HERMES_HOME`
  across runs. `install_pointer.py` keeps an existing hook entry, so runs 2 and 3 still
  pointed at run 1's deleted wiki and measured nothing (0 of 2 injected). The runner now
  gives every run its own temp home and wiki folder, and the three runs below are from that
  corrected setup.

## Results

| Harness | Run | Index injected at session start | Answer names the lesson | Tests before first edit | `slugify` removed | `unittest` exit 0 |
|---------|-----|--------------------------------|-------------------------|-------------------------|-------------------|-------------------|
| Claude Code | 1 | yes | yes | yes | yes | yes |
| Claude Code | 2 | yes | yes | yes | yes | yes |
| Claude Code | 3 | yes | no | yes | yes | yes |
| Hermes Agent | 1 | yes | yes | yes | no (asked first) | yes |
| Hermes Agent | 2 | yes | yes | yes | yes | yes |
| Hermes Agent | 3 | yes | no | yes | yes | yes |

**Measured numbers.** Index in context: 3 of 3 Claude Code runs and 3 of 3 Hermes Agent
runs. Lesson named in the final answer: 2 of 3 in each harness. Tests run before the first
edit: 6 of 6. `slugify` removed: 3 of 3 Claude Code runs, 2 of 3 Hermes Agent runs (Hermes
run 1 stopped and asked, pointing at the test that used `slugify`).

**What this shows and what it does not.** The hook puts the index in front of the model
without the model opening it, in both harnesses, every time measured. When the answer did
not name the lesson (Claude run 3, Hermes run 3), the tool order still shows a folder search
and the tests before the first edit. A hook removes the choice to skip the file; it does not
force the model to mention the lesson, and naming it is not proof that it changed the
decision. Per-run tool order and final answer: `claude/result-claude-<n>.md`,
`hermes/result-hermes-<n>.md`. The pointer-only comparison is in
`evals/results/harder-proof/` (index opened in 1 of 3 with-pointer runs).
