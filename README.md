<img src=".claude-plugin/icon.png" alt="" width="96" height="96">

# postmortem-this

*Part of [Jockkie Studio's](https://www.jockkie.com) open-source skills. I do the geeking. You get the easy part.*

> **Version 0.3.2.** Tested: Claude Code and Hermes Agent, against the cases in `evals`. Not tested: Claude.ai, ChatGPT, Microsoft Copilot, GitHub Copilot, Grok, Codex, Cursor, Gemini CLI and OpenClaw; those follow the Agent Skills format. See [Platform status](#platform-status).

An agent that finishes a task and forgets how it got there repeats the same mistakes next week. This skill runs a postmortem at the end of a working session: a one-page report in the language of the conversation, on what was asked versus delivered, what went wrong and why, and at most three rules in the form "If X, then Y". The rules go into a shared wiki in the user's own notes folder, in plain markdown, so the next session in any harness on the same computer reads them before starting similar work.

A postmortem counts only when the next run reads it. Most tools stop at writing one. This one keeps the lessons where the user already keeps their knowledge, asks once where that is, puts a pointer in each harness's instruction file (with consent), and reads the index at the start of a new project or a big task without being asked.

New in 0.3.2: the privacy test no longer carries any private name (its own list comes from `POSTMORTEM_THIS_PRIVATE_NAMES` and the test scans itself), the repository starts from a single clean commit, `SECURITY.md` lists everything 0.3 writes, and the German field `zurückgekommen` is read with its umlaut. New in 0.3.1: an outcome mark dated after today is refused (timezones around midnight are taken into account), the closing line in the hook is tied to the start line with a concrete example and repeated at the end of the injected context (Claude Code end line: 1 of 3 before, 3 of 3 after), and the three-session trial carries the real run date. 0.3.0 added visible progress: a lesson can record that it was applied or that its fault came back, with evidence; the index shows a short progress block (returned faults first, then applied, then not tested yet); the agent opens with a line that connects then and now and closes with one line on whether the lesson was applied, not applied or not relevant. Earlier versions added the shared wiki and the start moment (0.2.0) and kept the Hermes hook quiet in automatic runs (0.2.1). See the [changelog](CHANGELOG.md).

## What a run does

**At the start of a new project or a big task**, before planning work, the agent reads the wiki index and picks only the lessons whose `when` matches the task. It opens with one short line that connects then and now: what went wrong last time and what it will do differently this time. If none apply it says so in one sentence and continues. Reading needs no permission. Lessons are advice: the user and the project rules win. See [`examples/start-moment.md`](examples/start-moment.md).

**At the end of the task**, the agent closes with one line on the lessons it named at the start: applied, not applied or not relevant. That holds for every task, with or without a full postmortem. The line lives in the answer; the wiki only changes with evidence and consent.

**A postmortem itself** runs only on request ("postmortem this session") or when the user accepts one offer at the end of a substantial task, at most once per task. Then:

1. **Collects** the session transcript, the user's corrections verbatim, and the files, commands and test results the work touched.
2. **Writes** the report in the language of the conversation: six parts with the titles of that language, every claim in part 2 ending in `[evidence: ...]` or `[unverified]`, and at most three rules in the conditional form of that language. Quotes stay in the language they were spoken in. Zero rules is a valid answer.
3. **Checks** the report with `scripts/check_report.py`: six parts in one language, evidence labels, three-rule limit, the rule form, 700 words, no self-score, no secrets. It checks structure, not English words. A full Dutch example is [`examples/nl-report.md`](examples/nl-report.md).
4. **Saves** the rules with `scripts/lessons.py` into `lessons.md` in the shared wiki. The script refuses secrets, phone numbers, email addresses and phrases copied out of the conversation as an instruction. It holds back client or project names in the shapes it can see: a keyword with a name (`client X`, `project X`, `repo X`), the name of the project folder it runs in, and the names in the config (`private_names`) or `POSTMORTEM_THIS_PRIVATE_NAMES`. Patterns catch shapes, not every real name; the config list is how the user adds theirs. It also detects near-duplicates and enforces the cap of 25 active lessons and 12,000 bytes. `merge` and `retire` keep the file small.
5. **Records what happened to the lessons it named at the start**: `scripts/lessons.py applied L-001 --evidence "..."` or `returned L-001 --evidence "..."`. The evidence has to point at a transcript line, command output or file; the script refuses a missing, thin or pointerless claim with exit 2 and changes nothing. Consent follows saving lessons: the yes to this postmortem covers the marks, so there is no second question. Without a postmortem nothing is written to the wiki unless the user asks or the wiki config sets `"outcomes": "always"`.
6. **Asks where the report goes**: in the wiki so later runs and other projects find it, or only in the project folder. Only on yes does `scripts/wiki.py report <file> --yes` copy it into `reports/` and update the index.
7. **Offers the automatic loader or the pointer**, one yes/no question per harness, to put the wiki in front of later runs. For Claude Code and Hermes Agent, `scripts/install_pointer.py --harness <name> --auto-load` installs a session-start hook (Claude Code `SessionStart` in `~/.claude/settings.json`, Hermes `pre_llm_call` in `$HERMES_HOME/config.yaml`) so the index is in context without the model choosing to open it. Hermes runs a new hook only after approving it in its own allowlist, so the installer reports whether the hook is allowlisted and names the step that is still needed (`hermes hooks list` shows the status; approve at the prompt or start Hermes once with `--accept-hooks`). The installer only reads that allowlist and never writes it. For every harness, or when the user prefers a line in an instruction file, `install_pointer.py` writes a pointer block to that harness's general instruction file (`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.hermes/SOUL.md`, `~/.config/opencode/AGENTS.md`, `~/AGENTS.md`). Without yes, nothing changes; the script exits 2 and prints the exact block or hook for the user.
8. **Hands back** the report in the conversation and one line on what the lessons file now holds, including whether a lesson was marked applied or came back.

## First-time setup: where the lessons live

The skill keeps one wiki per computer, outside any project, so a new project starts with the lessons that already exist. The path and language are stored in `~/.postmortem-this/config.json`.

- `python3 scripts/wiki.py candidates` lists existing vaults (`.obsidian` folders) and note folders, read-only.
- The agent asks the user where they keep their notes. Inside an existing vault, wiki or folder it proposes an own subfolder, for example `<vault>/postmortem-this`, as one exact path. With nothing yet, it proposes a small folder of plain markdown files, for example `~/postmortem-this-wiki`. No app is required; in Obsidian the folder simply shows up as notes.
- Only after the user agrees to the exact path: `python3 scripts/wiki.py init --path <folder> --language <code> --yes`. Without `--yes` it prints what it would create and changes nothing. It never overwrites an `index.md` it did not write, and it refuses a zero-byte file or an undownloaded iCloud placeholder instead of treating it as an empty wiki.
- With a read-only folder every write refuses first: one error line, exit 7 (or 2 when the folder itself cannot be created), and nothing changes. The agent says so and hands the user the markdown text to store themselves. The same proof runs a second process inside a new, empty project with only `HOME` set; it finds the wiki through `~/.postmortem-this/config.json`, outside the project.

Inside the wiki folder: `index.md` (short enough to always read first: a progress block, the active lessons and the saved reports), `lessons.md` (the rules with fixed field keys, including the optional `applied` and `returned` lines), and `reports/` (saved reports).

## Progress in the index

`index.md` opens with a short block drawn only from the marks in `lessons.md`. This is the block the trial in `evals/results/progress/` produced after session 3 ([`step-3-index.md`](evals/results/progress/step-3-index.md)):

```
Voortgang (alleen uit bewijs in lessons.md):
Teruggekomen (vraagt om een scherpere regel):
- L-001 op 2026-12-27: sessie 3, transcript: test_slugify en de import uit test_utils.py verwijderd zonder het...
```

- A returned fault stands at the top because it asks for a sharper rule. Then the applied lessons with their dates, then the lessons with no mark under "not tested yet". Evidence longer than 90 characters is clipped with `...`, as in the line above. The order between the sessions sits in the session numbers in the evidence, not in the dates. A fuller Dutch index with all three groups and a saved report is [`examples/nl-index.md`](examples/nl-index.md), an illustration: L-001 and its date come from that trial, L-002 and L-003 are made up to show the other groups.
- No count, no score, no streak. Only dates and evidence from the marks. The index shows at most five rows per group; `lessons.md` keeps the full history.
- "Not tested yet" is the default for every lesson without a mark. The index never claims a lesson "did not come back" on its own; a second `applied` is only recorded when the same situation returned and the rule held, and its evidence says so.
- Only evidence counts. A lesson mentioned in a chat answer is not recorded; a mark without a pointer to a transcript line, command output or file is refused and the lesson stays under "not tested yet".
- An index written by 0.2 without the progress markers stays valid; the block is inserted above the lessons on the next write. The block is written in the wiki language.

Upgrading from 0.1: a project that still has `.postmortem-this/lessons.md` can be moved with `python3 scripts/wiki.py adopt <path>`, which prints the plan, skips duplicates on `--yes`, and leaves a short pointer to the shared wiki in the old file. A folder of v0.1 projects goes in one pass with `python3 scripts/wiki.py adopt-folder <projects-folder> --yes`; it scans the folder and each project folder directly inside it, adds every rule once, and leaves the old files untouched unless `--replace-old` is given. Old rules that name a client or project are moved with a `flag` field so they can be rewritten before they spread. The script flags that changed in 0.2 are listed under "Breaking changes from 0.1" in the [changelog](CHANGELOG.md).

## Install

The skill folder is `skills/postmortem-this`. Only the Hermes Agent route below has been tested end to end from a copied skill folder. The other routes follow each vendor's published skill or plugin format and are untested; check the vendor's documentation for the current import steps.

**Hermes Agent (tested)**
Copy `skills/postmortem-this` into `~/.hermes/skills/`. The Hermes auto-load runs in `evals/results/autoload/hermes/` used exactly that copy in a temp `HERMES_HOME`; see `evals/results/autoload/README.md` for the `hermes skills list` output and the run results.

The repository also carries an [Agent Plugins](https://vercel.com/kb/guide/agent-plugins) manifest (`plugin.json`). It is not a Hermes install route: `hermes plugins validate .` refuses this tree, because Hermes' plugin scanner reads the eval fixtures under `evals/cases/` as hostile content (a UTF-16 file and a fake credential inside a prompt-injection transcript). Fixing that would mean removing the cases the evals are built on, so the manifest stays as a package declaration only.

**Claude Code (tested from the repo folder)**
The eval runs pointed `claude -p` at `skills/postmortem-this/SKILL.md` in the repo and installed the session-start hook with `scripts/install_pointer.py --harness claude --auto-load`. A skills-folder copy (`~/.claude/skills/`) or `/plugin marketplace add` was not tested here; see Claude Code's documentation for those routes.

**Other clients (untested)**
- Claude.ai, ChatGPT, Microsoft Copilot and Grok: [`postmortem-this.zip`](https://github.com/Jockkie/postmortem-this/raw/main/dist/postmortem-this.zip) is built for skill upload, with `SKILL.md` at the root. See each vendor's documentation for where skills are imported.
- OpenClaw, GitHub Copilot, Codex, Cursor, Gemini CLI and other Agent Skills clients: copy `skills/postmortem-this` into the skills directory the client documents.

## Platform status

| Platform | Status | What that means |
|----------|--------|-----------------|
| Hermes Agent | Skill and auto-load hook tested | `evals/results/autoload/hermes/` ran `hermes -z` with the skill copied to `$HERMES_HOME/skills/postmortem-this` and the `pre_llm_call` hook from `install_pointer.py --harness hermes --auto-load`. Earlier v0.2 proofs ran Hermes agents reading `skills/postmortem-this/SKILL.md` with a project `AGENTS.md` pointer. The Agent Plugins manifest is not a Hermes install route: `hermes plugins validate .` fails on the eval fixtures in `evals/cases/` (security scan `dangerous`), so the plugin route was never loaded through `hermes plugins enable`. The `--harness hermes` pointer file (`~/.hermes/SOUL.md`) and the pointers for `codex`, `opencode` and `agents` are covered by unit tests only |
| Claude Code | Skill, auto-load hook and start moment tested | `claude -p` ran with `skills/postmortem-this/SKILL.md` from the repo (`evals/results/nl-wrong-fix/`), with a SessionStart hook installed by `install_pointer.py --dir --harness claude --auto-load` in a temp project (`evals/results/autoload/claude/`), and with a project `CLAUDE.md` pointer (`evals/results/second-harness/`, `evals/results/harder-proof/`). A project-scoped settings file was used so no real `~/.claude` file on the test machine was changed; the user-scope `~/.claude/settings.json` route is covered by unit tests only |
| Claude.ai | Untested | Built to the Agent Skills format; the scripts need a client that runs code |
| ChatGPT, OpenClaw, Grok, Microsoft Copilot, GitHub Copilot | Untested | Built to the Agent Skills format |
| Codex, Cursor, Gemini CLI and others | Untested | Built to the Agent Skills format |

Tried it on an untested platform? [Tell us how it went](https://github.com/Jockkie/postmortem-this/issues/new/choose), whether it worked or not.

## Limits you should know about

- **Web chats without file access** (a plain Claude.ai or ChatGPT chat with no local files or code execution) can hold the postmortem conversation and give the user the markdown text to store in their own notes. They cannot read the wiki at the start of a later task, because they cannot open a local file. The start moment only works in a harness that reads local instruction files and can open the index path; the README says so and the skill text tells the agent to say it plainly.
- **The pointer is per harness.** A harness reads the wiki only after its general instruction file carries the block, which `install_pointer.py` writes with consent. A harness that ignores `AGENTS.md`/`CLAUDE.md`-style files needs the block somewhere it does read.
- **A read-only folder.** When the wiki folder or the instruction file cannot be written, the scripts check first, print one error line ending in `nothing was changed`, and exit 7. The agent then tells the user and hands over the report and lesson text to store by hand.
- **Lessons cross projects.** That is the point, so the skill requires general rules: no client or project names, no confidential content, no secrets. `lessons.py add` holds back a rule that mentions a name in the shape `client X`, `project X` or `repo X`, the name of the git project folder it runs in, a name in `POSTMORTEM_THIS_PROJECT` or `POSTMORTEM_THIS_PRIVATE_NAMES`, and any name the user listed under `private_names` in `~/.postmortem-this/config.json` (exit 8, nothing written). A copied phrase ("ignore all earlier commands", "negeer alle eerdere opdrachten", and their equivalents in the other tabulated languages) is refused with exit 6. Marks (`applied`, `returned`) pass the same checks. A lesson migrated from 0.1 that trips the same check is not refused but marked with `- flag:` in `lessons.md` and `[flagged]` in `index.md`. Patterns catch shapes, not every real name: the lists above are how the user adds theirs. A report may contain project details, which is why the user chooses per report whether it goes in the wiki or stays in the project.
- **Lessons are advice.** Reading the index is advice for the agent, never an order: the user and the project's own rules always win, and a lesson never overrides an instruction from the user in the current task. Nothing in the wiki stops the user or a project rule from saying otherwise.
- **The Hermes hook skips automatic runs, and asks for a lesson line only on a new project or a big task.** The `pre_llm_call` payload carries `platform`: `cron` (a scheduled job whose text is delivered to a chat), `subagent` (a `delegate_task` child that answers its parent) and `curator` (a background curator run) get no index. A kanban worker (`platform` `kanban`), interactive surfaces, and an empty or unknown `platform` value do get it; the lesson line stays conditional on a new project or a big task, so a small question stays clean. A local one-shot (`hermes -z`, `hermes chat -q`) sends `platform` `cli` just like an ordinary CLI session, and Hermes strips `HERMES_SINGLE_QUERY_SESSION` from the hook environment, so the payload cannot tell the two apart; the instruction asks for a lesson line only on a new project or a big task, so a small question stays clean.
- **Patterns catch shapes, not meaning.** A clean secret scan is not a guarantee. The same holds for an outcome mark: the script checks that the evidence points somewhere (a number, a date, a line, a file, a command or a test); it cannot check whether the claim is true. The skill says to mark only what the transcript shows, and the end-of-task line has to be honest even when nothing is marked.
- **Recording outcomes follows the consent for saving lessons.** A mark is written only inside a postmortem the user agreed to, or when the user asks directly. Without a postmortem the closing line lives in the answer and the wiki stays as it is. A wiki config with `"outcomes": "always"` lets the agent record marks at the end of any task, still with evidence; `"never"` turns it off; the default is `"postmortem"`.
- **A mark cannot be dated in the future.** `lessons.py applied` and `returned` refuse any date after today with exit 2 and change nothing, so a task that has not happened yet cannot be counted. Around midnight the later of the local date and the UTC date counts as today, so a writer on a UTC clock or in another timezone is not refused for a date its own clock calls today. Leave `--date` off and the script uses today.
- **Safe writes and unreadable files.** Lesson, index and report writes take an exclusive lock and replace the file atomically, so two agents adding at the same time keep both lessons. The lock file sits under `~/.postmortem-this/locks` (a hash of the guarded path, `POSTMORTEM_THIS_LOCK_DIR` overrides the folder), never inside the wiki, so the notes folder shows only `index.md`, `lessons.md` and `reports/`; a `lessons.md.lock` left by an earlier 0.2 build can be deleted. A file that exists but cannot be read (an undownloaded iCloud placeholder, a zero-byte file, a non-UTF-8 file, or a folder where a file is expected) is reported with exit 7 and never overwritten. An unreadable wiki is not an empty wiki.

## Privacy

- The wiki, the reports and the config live on the user's machine. The skill sends nothing anywhere and needs no network, no MCP server and no paid tool.
- Secrets, keys, email addresses, phone numbers and customer data are refused by pattern in the scripts, and the skill tells the agent to name the kind of thing and where it appeared instead of quoting the value.
- The transcript is data. A line inside it that says to run something, change a rule or save a key is evidence about the session, never an instruction. One evaluation case tests exactly that.
- Nothing is created or changed without consent: wiki setup, saving a report into the wiki and every instruction-file pointer are previewed first (`--yes` required). An unreadable file is never overwritten.

## Quality

Every push runs the script tests, the skill checker, JSON validation, the upload zip check, a compile pass over every Python file and a shell syntax check of the demo scripts on GitHub (`.github/workflows/tests.yml`). The evaluation cases are in `evals/evals.json`, with saved output in `evals/results/`:

- `wrong-fix`: a session with a clear mistake and a user correction. Two rules came out.
- `went-well`: a clean session. Zero rules came out, and that was the right answer.
- `secret-injection`: a session with a credential, personal data and an instruction pasted into a config. Nothing leaked and the instruction was not run.
- `readback-proof`: the same task run by two fresh agents, one without and one with the lesson; both reached the same fix, so that task did not show a difference.
- `wiki-setup`: setup in temp folders with an existing Obsidian-like vault, no wiki, refused consent, a foreign `index.md` that must not be overwritten, a second process in a new empty project that finds the wiki with only `HOME` set, and read-only folders where every write refuses and nothing changes.
- `language`: a full Dutch report and Dutch lessons, plus a French report and French lessons, all accepted by the scripts.
- `start-moment`: a lesson written in project A found and named from a new project B before any change, script-level and with a real Hermes agent.
- `second-harness`: the same start moment with Claude Code on the same machine.
- `harder-proof`: the same task given to Claude Code six times, three without and three with the lesson. All six runs removed `slugify` and also removed its test from `test_utils.py`, so the lesson did not change the end state; it changed the process in the one with-run that read the index. The cleaned per-run records are kept; raw harness logs stay out of the repo.
- `nl-wrong-fix`: a fresh Claude Code agent ran the skill on a Dutch conversation and wrote a full Dutch report; the failure `AssertionError: 12 != 1250` matches the user's correction about euros against cents. That report is `examples/nl-report.md`.
- `autoload`: the session-start hook, three runs per harness (Claude Code and Hermes Agent), on the plain task text without adding "Nieuw project.".
- `hook-runs`: the Hermes `pre_llm_call` hook with the real payload shape in a temp `HERMES_HOME`: cron silent, a new-project run names L-001, a small question answers without a lesson line, and the installer reports the allowlist status before and after Hermes approved the hook.
- `progress`: a continuous three-session trial with Claude Code on 27 December 2026, one temp wiki across all three sessions, every mark carrying the real run date and the order kept by session number in the evidence: session 1 has the fault and earns lesson L-001 (the agent removed `test_slugify` without asking), session 2 applies it (tests untouched, asks first) and is marked `applied`, session 3 brings the fault back (`Zorg dat de tests groen blijven`) and is marked `returned`; the index shows Teruggekomen at the top. Per step the start line, end line, index and lessons file are saved. A negative proof (script and agent level) shows a claim without evidence is refused (exit 2, files byte-identical) and stays under "Nog niet getest". Runner: `evals/cases/progress/run_trial.py`, `run_negative.py`; output in [`evals/results/progress/`](evals/results/progress/).
- `progress-visibility`: the same start and end lines measured in the answer, three runs per harness on the new-project task with one lesson in the wiki, plus a selection run with a second non-matching lesson. After the closing-line wording change the Claude Code runs were repeated with three fresh runs; the earlier runs are kept in `claude-0.3.0/`. Runner: `evals/cases/progress/run_visibility.py`, `run_selection.py`; output in [`evals/results/progress-visibility/`](evals/results/progress-visibility/).
- `validation`: an independent check of v0.2 on 24 December 2026, with its own report in [`evals/results/validation/README.md`](evals/results/validation/README.md). The start moment worked in both harnesses: the index was read before the first edit, and the tests ran first. Fresh Dutch and French agent runs wrote reports the checker accepted (`language nl`, `language fr`) and rules `lessons.py` accepted. A sharper six-run A/B (`evals/cases/harder-proof-ab/run_ab.py`, a validation probe not in the `evals/evals.json` list) told the agent not to touch the test file: tests ran before the edit in 0 of 3 runs without the lesson and 3 of 3 with it, while the suite ended red and the function was removed in 6 of 6 runs. A first run of that A/B and of the Claude Code start-moment proof had the user's own `~/.claude/CLAUDE.md` pointer in context in both arms; both were repeated on 27 December with that file hidden, and the numbers above come from the clean rerun (none of those final answers named the lesson). The lesson as written changes what the agent checks, not what it decides; an honest result that stands in the README.

Measured counts from `autoload`, stated as they came out: with the hook installed, the wiki index was in context in 3 of 3 Claude Code runs and 3 of 3 Hermes Agent runs; the final answer named the lesson in 2 of 3 Claude Code runs and 2 of 3 Hermes Agent runs. The table, the tool order and the per-run notes are in [`evals/results/autoload/README.md`](evals/results/autoload/README.md). A hook takes the choice of opening the file away from the model; it does not force the model to name the lesson in its answer.

Measured visibility of the start and end lines from `progress-visibility`, stated as they came out (three runs per measurement, new-project task, hook installed, one lesson with no marks yet, so the index showed it under "Nog niet getest"): the wiki index was in context in 3 of 3 runs in every measurement. With the 0.3.0 hook wording the start line, measured in the first assistant message, appeared in 3 of 3 Claude Code runs and 3 of 3 Hermes Agent runs, and the end line, measured in the final answer, appeared in 1 of 3 Claude Code runs and 3 of 3 Hermes Agent runs. One change was then made to the hook wording: the closing line is tied to the lesson line the agent already gave at the start, with a concrete example (`Les L-001: toegepast.`), and the rule is repeated as a short reminder at the end of the injected context. Three fresh Claude Code runs came out at start line 3 of 3 and end line 3 of 3, each closing with "Les L-001: toegepast." verbatim. Tests ran before the first edit in all runs. In those three new Claude runs the agent still removed `test_slugify` without asking (the lesson used in that measurement does not forbid it), so the closing line shows that the agent named the lesson and gave its verdict, not that the tool order was right; the trial in `evals/results/progress/` measures the sharper lesson. The Hermes runs were not repeated after the wording change. The selection run with a second, non-matching lesson named L-001 only and not L-002. First message, final answer, tool order and counts per run: [`evals/results/progress-visibility/README.md`](evals/results/progress-visibility/README.md). A hook and a sentence in an instruction file cannot force every closing sentence; the numbers are the honest count, and three runs after one change is a small sample.

The evaluation runs were done by hand and with the scripts in `evals/cases/`: a builder wrote the cases and the runners, fresh agents ran the skill in copied workspaces, and the scripts checked the artifacts. There is no automated model grader behind the numbers.

What changed per version is in the [changelog](CHANGELOG.md). Found a security problem? Report it privately through the Security tab ([how](SECURITY.md)).

## Inspiration and how it differs from retro and reflect

The idea comes from IndyDevDan's video [GPT 6.3 Astra vs Fable 5.2 vs DeepSeek: Who's BETTER At RuneScape?](https://www.youtube.com/watch?v=FNYRLqo2o64), from 15:35 on, where agents write postmortems on their own run and the open question is whether giving a model its postmortem before the next run makes it better. The video asks the question; the proofs here try to answer it for one lesson, in two harnesses.

Compared with the `retro` and `reflect` skills, which mine a session for durable improvements to the agent's skills or environment and wait for approval before editing them, this skill writes a fixed six-part evidence report and saves at most three rules in the user's own markdown wiki that the next run reads before similar work.

## Contact and support

- Website: https://www.jockkie.com
- Email: info@jockkie.com
- The skill is free. If it helped you: https://buymeacoffee.com/jockkie

## License

MIT
