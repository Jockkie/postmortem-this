# wiki-setup

Proof for the one-time setup of the shared wiki and of the pointer that makes another harness
read it, run entirely in throwaway folders.

- `transcript.txt` is the literal output of `bash evals/cases/wiki-setup/demo.sh` (temp HOME,
  temp config, nothing touches a real vault or a real instruction file), with the repo path,
  the temp folder and the user name replaced by `$REPO`, `<tmp>` and `user`.
- `evals/cases/wiki-setup/demo.sh` is the script that produced it.

Scenarios, each in its own temp HOME:

1. **An existing Obsidian-like vault.** `wiki.py candidates` lists the vault (`.obsidian` present) and a notes folder. `wiki.py init --path <vault>/postmortem-this --language nl` without `--yes` prints the exact path and what it would create, exits 2, and creates nothing (no folder, no config). With `--yes` it creates `index.md`, `lessons.md`, `reports/` in the subfolder and writes `~/.postmortem-this/config.json`; both files are in Dutch.
2. **No wiki at all.** `wiki.py candidates` finds nothing and suggests a folder of plain markdown files. The preview exits 2 and leaves the home empty. `--yes` creates `index.md`, `lessons.md`, `reports/`; no app is needed.
3. **Refused consent for the pointer.** `install_pointer.py --harness hermes` prints the block and exits 2; no `.hermes` folder and no `SOUL.md` is created. Only after `--yes` is `SOUL.md` written. (The same consent gate is covered in `tests/test_pointer.py` for `claude`, `codex`, `opencode` and `agents`.)
4. **A folder that already holds a foreign `index.md`.** `wiki.py init` refuses with exit 7 and leaves the file byte for byte as it was.
5. **The chosen place is found without project context.** `wiki.py init` runs with `POSTMORTEM_THIS_HOME` unset, so the config goes to the default `~/.postmortem-this/config.json` under the temp home. Then a separate process starts inside a new, empty project folder with an environment holding only `HOME` and `PATH` (`env -i`): `wiki.py status` finds the wiki, and `lessons.py add` writes `L-001` into the wiki and into its index, while the project folder stays empty (0 files). The config path sits under the user home, outside every project and outside the repo. The same proof is a unit test in `tests/test_wiki.py` (`test_second_process_finds_the_wiki_without_project_context`).
6. **A read-only wiki folder.** After `chmod 555` on the wiki folder, `wiki.py index`, `wiki.py report --yes`, `wiki.py adopt --yes` and `lessons.py add` each print one error line ending in `nothing was changed` and exit 7; no traceback. `reports/` stays empty and `index.md` and `lessons.md` are byte for byte unchanged (`cmp`). The same is covered by unit tests in `tests/test_wiki.py`, `tests/test_lessons.py` and `tests/test_pointer.py`.
7. **A read-only parent folder.** `wiki.py init --yes` on a path inside a read-only folder exits 2 with a single error line, creates no folder and writes no config.

Also covered by the unit tests in `tests/test_wiki.py`: a zero-byte `index.md` and an iCloud placeholder (`.index.md.icloud`) are reported as unreadable and never overwritten; a second location needs `--replace`; an unsupported language is refused.

The case where the agent has no way to store files (a web chat without file access) cannot be shown by a script. The skill text says to tell the user so and hand over the markdown text; the README states the same limit.
