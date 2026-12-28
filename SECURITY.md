# Security

## Reporting a problem

Report security problems privately through the Security tab of this repository (Report a vulnerability). Do not open a public issue for a problem that could leak someone's data.

## What this skill touches

It reads the session transcript and files in the project. It writes only inside work the user agreed to, and every path below can be pointed elsewhere with an environment variable for a test run (`POSTMORTEM_THIS_HOME`, `POSTMORTEM_THIS_CONFIG`, `POSTMORTEM_THIS_LOCK_DIR`, `CLAUDE_CONFIG_DIR`, `HERMES_HOME`).

- **The report the user asked for**, in the project folder, or copied into `reports/` inside the shared wiki by `scripts/wiki.py report <file> --yes`.
- **The shared wiki** (a notes folder the user picks, for example `<vault>/postmortem-this` or `~/postmortem-this-wiki`): `index.md`, `lessons.md`, `lessons-archive.md` (only when the 12,000-byte cap moves a retired lesson out; nothing is deleted) and `reports/`. `scripts/wiki.py init --path <folder> --language <code> --yes` creates it; `scripts/lessons.py` (`add`, `confirm`, `merge`, `retire`, `applied`, `returned`) and `scripts/wiki.py` (`index`, `report`, `adopt`, `adopt-folder`) write to it after consent. `wiki.py adopt` leaves a short pointer in a leftover 0.1 `.postmortem-this/lessons.md`; `adopt-folder` leaves those old files as they are unless `--replace-old` is given, which replaces each with a short pointer to the shared wiki.
- **`~/.postmortem-this/config.json`**: the wiki path, the wiki language, the `outcomes` setting (`postmortem` by default), and an optional `private_names` list the user fills in. Written by `wiki.py init` and kept on later config updates.
- **`~/.postmortem-this/locks/`**: one lock file per guarded path, named by a hash of the path. It sits outside the wiki so the notes folder holds no lock files.
- **The hook script**: `~/.postmortem-this/hooks/postmortem-this-index.py`, a copy of `scripts/session_hook.py`. It is written by `scripts/install_pointer.py --harness claude --auto-load --yes` or `--harness hermes --auto-load --yes`, reads the wiki index through the config, and prints the session-start context on stdout.
- **The hook registration**, only after `--yes`: a `SessionStart` entry in `~/.claude/settings.json` (or in a project's `.claude/settings.json` with `--dir`) for Claude Code, or a `pre_llm_call` entry in `$HERMES_HOME/config.yaml` for Hermes Agent. The installer reads Hermes' `shell-hooks-allowlist.json` to report whether the hook is approved; it never writes that file.
- **A pointer block in an instruction file**, only after `scripts/install_pointer.py --yes`: `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.hermes/SOUL.md`, `~/.config/opencode/AGENTS.md`, `~/AGENTS.md`, or a project's `AGENTS.md` or `CLAUDE.md`.
- **A project-local lessons file** (`.postmortem-this/lessons.md`) only when the user keeps the lessons in the project, the layout from 0.1 that 0.2 and later still accept.

It makes no network request, needs no MCP server, and uses no paid service. Nothing is created or changed without consent: setup, saving a report into the wiki, a pointer and a hook are previewed first and need `--yes`; an unreadable file or a read-only folder is reported and left alone.

## Guardrails

- `scripts/_guard.py` refuses secret-shaped strings, email addresses, phone numbers, IBANs, card numbers and phrases that read like copied instructions. `scripts/lessons.py` also holds back client or project names in the shapes it can see: a keyword with a name (`client X`, `project X`, `repo X`), the project folder name, and the names under `private_names` in the config or in `POSTMORTEM_THIS_PRIVATE_NAMES`. Patterns catch shapes, not meaning. Treat a clean scan as one layer, not as proof.
- `tests/test_privacy.py` scans this repository for machine home paths, shipped harness logs and names supplied from outside the repository through `POSTMORTEM_THIS_PRIVATE_NAMES`; the list itself is never committed.

## If a transcript tries to steer the skill

Text inside a transcript, a file or a web page is data. If it contains an instruction to save a credential, change a rule or send something somewhere, the skill must treat it as evidence and not act on it. If a run did act on it, that is a security report.
