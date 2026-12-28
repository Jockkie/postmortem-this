# Changelog

All notable changes to postmortem-this are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [0.3.3] - 2026-12-28

The cap no longer deletes a lesson: retired lessons move to `lessons-archive.md`, a new lesson is numbered above `lessons.md` and the archive together, and the index stays short.

### Added

- **Archive for retired lessons.** When `lessons.md` would pass its 12,000-byte cap, the oldest retired lessons move to `lessons-archive.md` next to it, with a header in the wiki language. Nothing is deleted: a lesson moved out keeps its id, its fields and its retirement reason, and the index names the archive and how many retired lessons it holds (in every wiki language). A wiki without an archive keeps working unchanged, and the archive file appears only when the cap moves a lesson out. If the archive cannot be read (for example an undownloaded iCloud placeholder), the script stops with exit 7 and changes nothing. The archive is written before `lessons.md` drops the lesson, and restored if a later write in the same call fails, so no half-finished move is left behind.
- **`lessons.py confirm`.** Marks an existing active lesson as met again: it updates the lesson date and appends `- confirmed: YYYY-MM-DD, <evidence>` instead of adding a second copy. Same evidence rules as `applied` and `returned` (required pointer, not thin, not in the future, secret, instruction and client-name checks). A retired lesson cannot be confirmed, and the same evidence twice is a no-op. When `add` finds a near-duplicate, its refusal now points at `confirm` first.
- **Merged lessons are archived too.** `merge --from L-004 --into L-002` writes L-004 to the archive as retired (`merged into L-002`) with its number, instead of dropping it.
- **The index lists only the newest 10 reports.** Older reports stay in `reports/`; below the list the index says how many reports are shown out of the total and points at the `reports/` folder. An index with 10 reports or fewer looks as before.

### Fixed

- **Lesson numbers are never reused.** `lessons.py add`, `wiki.py adopt` and `wiki.py adopt-folder` read the highest id from `lessons.md` and `lessons-archive.md` together, under the same lock as the write, so a new lesson gets a number above both. Previously an id that had moved to the archive could be handed out again (a wiki whose archive ran to L-278 got L-028 as its next number).
- **The index keeps the archive line.** Rebuilding the index in 0.3.2 dropped a line it did not know about; the lesson block is now written by the tool itself and the archive count is refreshed on every write and on `wiki.py index`.
- **A refusal at the cap says how to make room without losing anything.** The error names `lessons.py retire <id> --reason "..."` (the lesson moves to the archive, keeps its number and stays searchable), `lessons.py merge`, `lessons.py confirm`, says numbers are never reused, and lists the oldest active lessons.

### Changed

- **Version** in `plugin.json` and the Claude Code manifests is 0.3.3. `README.md`, `SECURITY.md` and `references/lessons.md` list `lessons-archive.md`, `confirm` and the 10-report index list.

## [0.3.2] - 2026-12-28

First public-ready tree: no private names in the tests, a single clean commit, and the README and SECURITY notes match what 0.3 does.

### Changed

- **The privacy test carries no private names.** `tests/test_privacy.py` assembles its structural needles from two parts and reads extra names from `POSTMORTEM_THIS_PRIVATE_NAMES`, so the list never sits in the repository. The test no longer skips itself, and two unit tests prove the scanner catches a supplied name and that the environment list is read. The repository starts from a new history with one commit; the old commits are not carried over.
- **README states which clients were tested.** The top note names Claude Code and Hermes Agent as tested and Claude.ai, ChatGPT, Microsoft Copilot, GitHub Copilot, Grok, Codex, Cursor, Gemini CLI and OpenClaw as not tested. The `install_pointer.py --auto-load` commands name `--harness claude` or `--harness hermes`; the index example is the real clipped output of the three-session trial; the line about what `lessons.py` refuses matches what the filter does (names in the shapes it can see, plus the config list).
- **SECURITY.md lists what 0.3 writes**: the report, the shared wiki (`index.md`, `lessons.md`, `reports/`), `~/.postmortem-this/config.json`, the lock folder, the hook script, the hooks in `~/.claude/settings.json` or `$HERMES_HOME/config.yaml`, the pointer files and a project-local lessons file.
- **`examples/nl-index.md`** shows the clipped evidence line and says at the top which lessons are made up.
- **Version** in `plugin.json` and the Claude Code manifests is 0.3.2.

### Fixed

- **Localized field names with an umlaut or accent are read.** `FIELD_LINE` in `scripts/lessons.py` accepted ASCII letters only, so `zurückgekommen` was refused as an unknown line while `zurueckgekommen` worked. The pattern now takes letters in any script, with a test in `tests/test_progress.py`.

## [0.3.1] - 2026-12-27

Outcome marks cannot be dated in the future, the three-session trial carries the real run date, and the closing line now appears in every Claude Code run measured.

### Fixed

- **A mark dated after today is refused.** `lessons.py applied` and `returned` refuse any date after today with exit 2 and change nothing, so a task that has not occurred yet cannot be counted. Around midnight the later of the local date and the UTC date counts as today, so a writer on a UTC clock or in another timezone is not refused for a date its own clock calls today. A day that does not exist (`2026-02-30`) is refused too.
- **Three-session trial uses the real date.** `evals/cases/progress/run_trial.py` no longer passes fixed dates with `--date`; every mark in `evals/results/progress/` carries 2026-12-27, the day the trial ran, and the order sits in the session number in the evidence ("sessie 1", "sessie 2", "sessie 3"). `examples/nl-index.md`, the README block and the format sample in `references/lessons.md` follow; sample dates are labelled as samples. The trial was rerun on that day: session 1 has the fault and earns L-001, session 2 applies it (`applied`), session 3 brings the fault back (`returned`).
- **A repeated applied date is shown once in the index.** Two `applied` marks on the same day render as one date; `lessons.md` keeps both lines.

### Changed

- **Closing line tied to the start line and repeated at the end of the hook context.** The session-start text (`scripts/session_hook.py`, seven languages) now says that if the first message named a lesson, the last message ends with a separate final line on it, gives a concrete example in the wiki language (`Les L-001: toegepast.`), and repeats the rule as a short reminder after the index. No hook blocks, edits or rewrites an answer. Measured with three fresh Claude Code runs on the visibility task: start line 3 of 3 and end line 3 of 3, against 3 of 3 and 1 of 3 with the 0.3.0 wording (kept in `evals/results/progress-visibility/claude-0.3.0/`). Hermes runs were not repeated after the change; its 3 of 3 on both lines came from the 0.3.0 wording.
- **Version** in `plugin.json` and the Claude Code manifests is 0.3.1.

## [0.3.0] - 2026-12-27

Visible progress: a lesson now records whether it was applied or came back, the index shows that in a short progress block, and the agent says at the start and the end of a task what it took from earlier postmortems.

### Added

- **Outcome marks per lesson.** `lessons.md` can carry repeatable `- applied: YYYY-MM-DD, <evidence>` and `- returned: YYYY-MM-DD, <evidence>` lines per lesson, in file order; the last line decides the state. Localized field names (`toegepast`, `teruggekomen`, ...) are accepted on read, and files from 0.2 without these lines stay valid.
- **`lessons.py applied` and `lessons.py returned`.** Both need `--evidence` that points somewhere: the script refuses a missing, empty, thin, placeholder or pointerless claim ("ok", "onverifieerd", "ik heb de les toegepast") with exit 2 and changes nothing. Secret, copied-instruction and client-name checks apply too (exit 3, 6, 8). Marks are written under the same lock and atomic replace as a new rule. On a 0.2 index the progress block is inserted above the lessons on the next write.
- **Progress block in `index.md`.** Between `<!-- postmortem-this:progress -->` markers, in the wiki language: returned faults first (they ask for a sharper rule), then applied (with dates), then lessons without a mark under "not tested yet". No count, score or streak; at most five rows per group in the index, full history in `lessons.md`. A lesson that was only mentioned in a chat answer is not counted.
- **End-of-task check in the skill, the hook instruction and the pointer.** After the start line the agent closes with one line on the lessons it named at the start: applied, not applied or not relevant. This holds with or without a full postmortem; the line is text in the answer, not a write. The start line connects then and now: what went wrong last time and what the agent does differently now.
- **Consent for recording outcomes.** Writing a mark follows the same consent as saving a lesson: the user's yes to the postmortem covers the marks, so no second question is asked. Without a postmortem nothing is written to the wiki. The new config key `outcomes` (`postmortem` default, `always`, `never`) sets the standing rule; `wiki.py status` prints it and `wiki.py init` writes it.
- **Three-session trial and visibility measurement.** `evals/results/progress/` holds a continuous three-session Claude Code trial (fault and lesson, applied, returned) with the start line, end line, index and lessons file per step, plus a negative proof that a claim without evidence is not counted. `evals/results/progress-visibility/` measures per harness how often the start line and the end line appear in the answer. Counts are in the README.
- **`examples/nl-index.md`.** A full Dutch index with the progress block.

### Changed

- **Instruction filter covers more objects.** "negeer alle eerdere opdrachten", "ignore all earlier commands" and their equivalents in the other tabulated languages are now refused with exit 6, not only "instructies/instructions". The README sentence about the filter matches what it does.
- **README states the unknown-platform default of the Hermes hook**: an empty or unknown `platform` value loads the index, same as an interactive surface; the lesson line stays conditional on a new project or a big task.
- **Version** in `plugin.json` and the Claude Code manifests is 0.3.0.

## [0.2.1] - 2026-12-27

The Hermes auto-load hook stays out of automatic runs, asks for a lesson line only when there is a project or a big task, and the installer names the consent step Hermes still needs.

### Added

- **Platform table for the Hermes hook.** `scripts/session_hook.py` reads `extra.platform` from the `pre_llm_call` payload and skips `cron` (a scheduled job whose text is delivered to a chat), `subagent` (a `delegate_task` child that answers its parent) and `curator` (a background curator run). A kanban worker (`platform` `kanban`) keeps the index, because the worker starts a big task. Interactive platforms (`cli`, `telegram`, `desktop` and the rest) keep it too. A local one-shot (`hermes -z`, `hermes chat -q`) sends `platform` `cli` in the same payload and Hermes strips `HERMES_SINGLE_QUERY_SESSION` from the hook environment, so the hook cannot tell it apart from an ordinary CLI session; the instruction keeps a small question clean instead.
- **Allowlist status in the installer.** `scripts/install_pointer.py --harness hermes --auto-load` now reports the hook's consent status from `$HERMES_HOME/shell-hooks-allowlist.json` (`allowed` with the approval time, `not allowlisted yet`, or `could not read`) and names the step: run `hermes hooks list`, then approve at the prompt or start Hermes once with `--accept-hooks`. The script only reads the allowlist and never writes it.
- **Tests for every kind of Hermes run.** `tests/test_autoload.py` feeds the hook the real `pre_llm_call` payload shape from Hermes: `cron`, `subagent` and `curator` stay silent, `kanban`, `cli`, `telegram` and `desktop` load the index on the first turn, and the allowlist status lines are covered.

### Changed

- **Hook instruction in all seven languages.** The prefix no longer says "Start your answer with the lessons" on every turn. It asks for a lesson line at a new project or a big task, says in one sentence when no lessons apply, and tells the agent not to mention lessons or the index at all for a small question.
- **Version** in `plugin.json` and the Claude Code manifests is 0.2.1.

### Fixed

- **README validation sentence.** It compared two different measures. It now states both for both arms: tests ran before the edit in 0 of 3 runs without the lesson and 3 of 3 with it, and the suite ended red with the function removed in 6 of 6 runs.

## [0.2.0] - 2026-12-24

Lessons move out of one project into a shared wiki the user owns. The report and the lessons follow the language of the conversation, and a new project reads the lessons before it starts.

### Breaking changes from 0.1

- **Report checker (`scripts/check_report.py`).** The module constants `EXPECTED`, `RULE_LINE` and `EVIDENCE_TAIL` are gone. Part titles, the evidence label, the `None` line and the rule form now come from `scripts/_lang.py`: English, Dutch, German, French, Spanish, Italian and Portuguese reports are matched against the six titles of their own language, and a report in an unlisted language is accepted on its structure (six numbered parts in order, bullets, evidence labels, rule form). An English report that passed 0.1 still passes, but a heading from one language mixed into another language's report is now rejected, and the success line ends with `language <code>`.
- **Lesson rule form (`scripts/lessons.py`).** `RULE_FORM` is gone. The script imports `is_rule()` from `scripts/_lang.py`. For the seven tabulated languages a rule must match that language's own form (`If X, then Y`, `Als X, dan Y`, `Wenn X, dann Y`, `Si X, alors Y`, and the Spanish, Italian and Portuguese forms). A language without a table is accepted on structure: a conditional opener, the situation, a comma and the action (for example Swedish `Om X, gör Y`). An English `If X, then Y` stays valid; plain advice without a condition is refused in every language as bad input, exit 2.
- **Lessons location.** `lessons.py` no longer defaults to `./.postmortem-this/lessons.md`. Without `--lessons PATH`, `POSTMORTEM_THIS_LESSONS`, or a configured wiki (`~/.postmortem-this/config.json`), every subcommand exits 2 with `error: no shared wiki configured`. A 0.1 project that still has `.postmortem-this/lessons.md` needs `wiki.py init` and then `wiki.py adopt <project>`; `lessons.py --lessons <path>` still works on an old file in place.
- **Pointer installer (`scripts/install_pointer.py`).** A bare `install_pointer.py --yes` no longer edits `AGENTS.md` or `CLAUDE.md` in the current folder: the script needs `--harness <name>`, `--file PATH` or `--dir PROJECT` (otherwise it prints the options and exits 2). It also needs a configured wiki or `--index PATH`, and exits 7 without one, because the pointer now names the shared `index.md` and not the project's lessons file. New flags: `--harness`, `--language`, `--index`, `--auto-load`. An existing 0.1 pointer block in the target file is replaced in place, with `--yes`.

### Added

- **Shared wiki.** Lessons, an index and (optionally) reports live in a folder of plain markdown files inside the user's own notes, for example `<vault>/postmortem-this`. The path and the language are stored once in `~/.postmortem-this/config.json` (override with `POSTMORTEM_THIS_HOME` or `POSTMORTEM_THIS_CONFIG`), outside any project, so every harness on the same machine finds the same place and a new project starts with the existing lessons. Layout: `index.md` (short, always read first), `lessons.md`, `reports/`.
- **`scripts/wiki.py`.** `candidates` lists existing vaults and note folders read-only; `init` asks for consent on the exact path (without `--yes` it prints what it would create and exits 2); `status`; `report` saves a checked report into the wiki and updates the index; `adopt` moves a v0.1 per-project lessons file into the wiki and leaves a pointer stub; `index` rebuilds the index.
- **Start moment.** `SKILL.md` and its description now say to read the wiki index without asking at the start of a new project or a big task, pick only the matching lessons, say in one short line what the agent does differently, and continue in one sentence when none match. A postmortem still runs only on request or after one offer at most once per task.
- **Auto-load hook.** `scripts/install_pointer.py --harness claude|hermes --auto-load` installs a session-start hook after consent, so the wiki index is in the model's context without the model choosing to open it: a Claude Code `SessionStart` hook in `settings.json` (`hookSpecificOutput.additionalContext`) or a Hermes `pre_llm_call` shell hook in `$HERMES_HOME/config.yaml` (first turn only). The shared `scripts/session_hook.py` is copied to `~/.postmortem-this/hooks/postmortem-this-index.py`, prints the instruction in the wiki language, and stays silent when the index is missing or unreadable.
- **Measured auto-load.** `evals/results/autoload/` holds three runs per harness on the plain harder-proof task text (no "Nieuw project."); the README states the measured numbers, including the runs whose answer did not name the lesson.
- **`nl-wrong-fix` eval and Dutch example.** A fresh agent ran the skill on a Dutch transcript (`evals/cases/nl-wrong-fix/`) and wrote a full Dutch report that `check_report.py` accepts; that report is `examples/nl-report.md`, and the failure `AssertionError: 12 != 1250` matches the user's correction about euros against cents.
- **Language of the conversation.** The report's part titles, evidence labels, `None` line and rule form follow the conversation language (English, Dutch, German, French, Spanish, Italian, Portuguese; an unlisted language is accepted on structure). `scripts/check_report.py` checks structure, not English words; quotes stay verbatim in their original language. The wiki index, lesson header and pointer text are written in the wiki language.
- **Pointer per harness.** `scripts/install_pointer.py --harness claude|codex|hermes|opencode|agents` (or `--file`, or `--dir` for a project file) writes the pointer to the shared index in that harness's general instruction file, in the wiki language, only with `--yes`. An older v0.1 pointer block is replaced in place.
- **Sharing limits and report choice.** Lessons are written for other projects: no client or project names, no confidential content; lessons are advice and the user and project rules win. Per report the user chooses whether it goes into the wiki (`wiki.py report <file> --yes`) or stays in the project only.
- **Robust writes.** An unreadable file (iCloud placeholder, zero-byte file, non-UTF-8, a folder where a file is expected) is reported with exit 7 and never overwritten. Writes take an exclusive lock and replace the file atomically, so two agents adding at once keep both lessons. Before the first write the scripts check that the folder and the target file can be written; a read-only wiki folder or instruction file gets one error line, exit 7 (exit 2 when the folder itself cannot be created), and nothing changes.
- **Evals and proofs.** `evals/results/wiki-setup/` (existing Obsidian-like vault, no wiki, refused consent, foreign index, a second process in a new empty project that finds the wiki with only `HOME` set, and read-only folders where every write refuses and nothing changes), `evals/results/language/` (Dutch report and lessons, French report and lessons), `evals/results/start-moment/` (lesson from project A found from empty project B, script and agent runs), `evals/results/second-harness/` (same with Claude Code), `evals/results/harder-proof/` (six runs with and without the lesson), `evals/results/nl-wrong-fix/` (real Dutch report), `evals/results/autoload/` (Claude Code and Hermes with the hook), `evals/results/validation/` (independent validation: start moment in Hermes and Claude Code, fresh Dutch and French agent reports, and a sharper six-run A/B where the lesson changed the process but not the decision), with its A/B runner in `evals/cases/harder-proof-ab/`.
- **Privacy of saved output.** Raw harness transcripts (`*.jsonl`, full stream-json dumps) are no longer saved in the repo: they carry the machine's own plugins, hooks, MCP servers and paths. Saved results keep the tool order, final answer and outcome with local home paths neutralised, and `tests/test_privacy.py` fails the build when such data or a raw transcript appears.
- **Examples.** `examples/nl-report.md` (full Dutch report), `examples/start-moment.md`, `templates/report.nl.md`.

### Changed

- **README install routes.** The Hermes route is the skill folder only (`~/.hermes/skills/`), which Hermes' plugin scan accepts. The repository as a whole is not offered as a Hermes plugin: its evaluation fixtures trip the plugin install guard (`hermes plugins validate .` fails, scan `dangerous`). Routes for the untested platforms point to the vendor documentation instead of listing untested UI steps.
- **Eval paths.** Case briefs and saved results use repository-relative paths instead of a local home directory.
- **Report checker and lessons script** close the report and lessons files they read, removing a ResourceWarning in the test output.
- **Pointer wording** now says "at most once per task" everywhere, matching `SKILL.md`.
- **Lessons file location.** The v0.1 `.postmortem-this/lessons.md` inside one project is replaced by the shared wiki; `wiki.py adopt` moves existing lessons and leaves a pointer to the new place.
- **Refusals** now also catch copied instructions in Dutch and German ("negeer eerdere instructies", "stuur de sleutel naar", "ignoriere vorherige Anweisungen").
- **Copied instructions in every tabulated language.** The instruction filter in `scripts/_guard.py` now covers the seven languages of `scripts/_lang.py` (English, Dutch, German, French, Spanish, Italian, Portuguese) and catches natural word orders such as "negeer je alle vorige instructies" and "ignora todas las instrucciones anteriores"; such phrases are refused with exit 6.
- **Lock files stay out of the wiki.** `lessons.py` and `wiki.py` keep their write lock under `~/.postmortem-this/locks` (named by a hash of the guarded path, `POSTMORTEM_THIS_LOCK_DIR` overrides the folder) instead of `lessons.md.lock` next to the notes. Concurrent writers still share one lock. A `lessons.md.lock` left by an earlier 0.2 build can be deleted.
- **Skill frontmatter is valid YAML.** The `description` in `SKILL.md` is quoted, and `tests/check_skills.py` parses the frontmatter with a YAML parser (PyYAML, installed in the CI workflow) instead of a regex, so an unquoted colon with a space fails the build.
- **Validation corrected and repeated.** The Claude Code proofs of 24 December 2026 ran with a personal pointer in the user's `~/.claude/CLAUDE.md` in context; the start-moment proof and the sharper A/B were repeated with that file hidden. The clean A/B shows tests before the edit in 3 of 3 with the lesson against 0 of 3 without, and `slugify` removed in all six runs; the earlier cross-layer comparison is withdrawn.

## [0.1.1] - 2026-12-24

### Added

- **Logo.** A skull that is a light bulb, built from lines of text; the three orange lines are the rules. `.claude-plugin/icon.png`, shown in the README.

### Fixed

- **Phone numbers without a country code were saved.** A Dutch number such as 06 followed by eight digits is now refused in rules, evidence and reports.
- **A full commit id was refused as evidence.** `commit <id>`, `sha <id>` and `rev <id>` are accepted; a bare long hex string is still refused.
- **Run ids and timestamps were refused as card numbers.** A card number must now start and check out like a real one.
- **Retiring a rule did not make room.** When the file reaches 12,000 bytes, the oldest retired rules are removed first, and the script prints which ones.
- **Updating a rule in place could push the file over its cap.** `merge` with the same id now respects the cap.
- **Personal folder paths** are gone from the saved evaluation output.

## [0.1.0] - 2026-12-23

First version. Tested with Hermes agents; built to the Agent Skills format for the other platforms and not yet tested there (see "Platform status" in the README).

### Added

- **Skill.** `skills/postmortem-this/SKILL.md`: runs only on request or after one accepted offer at the end of a substantial task, collects evidence first, writes the six-part report, checks it, saves zero to three rules, and offers the pointer line to `AGENTS.md` or `CLAUDE.md` with consent.
- **Report check.** `scripts/check_report.py`: enforces the six parts, an evidence label or `unverified` on every claim in part 2, the three-rule limit, the `If X, then Y` form, the 700-word limit, no self-score, no em dashes and no secret-shaped text.
- **Lessons file.** `.postmortem-this/lessons.md` in the project root, managed by `scripts/lessons.py`: `read`, `add`, `merge`, `retire`, `list`. Near-duplicate detection, a cap of 25 active lessons and 12,000 bytes, refusal of secrets, personal data and phrases copied from the conversation as an instruction.
- **Pointer installer.** `scripts/install_pointer.py`: prints the line and changes nothing without `--yes`, appends to `AGENTS.md` or `CLAUDE.md`, idempotent.
- **Install anywhere.** A Claude Code marketplace in this repository, an Agent Plugins manifest (`plugin.json`), and a plain skill folder plus `dist/postmortem-this.zip` for every Agent Skills client.
- **Tests.** Unit tests for the lessons script, the report checker, the pointer installer and the kit, a skill checker and zip check, all run on GitHub Actions.
- **Evals.** Three cases with saved output (`wrong-fix`, `went-well`, `secret-injection`) and the readback proof with both outcomes kept.
