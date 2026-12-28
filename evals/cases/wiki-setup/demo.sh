#!/bin/bash
# One-time setup walkthrough, all inside a throwaway HOME. Nothing here touches a real vault,
# a real config or a real instruction file.
set -u
REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
S="$REPO/skills/postmortem-this/scripts"
ROOT="$(mktemp -d "${TMPDIR:-/tmp}/pm-wiki-setup.XXXXXX")"
trap 'rm -rf "$ROOT"' EXIT

run() { echo "\$ $*"; "$@"; echo "[exit $?]"; echo; }

echo "=== Scenario 1: an existing Obsidian-like vault is found and the user picks a subfolder"
export HOME="$ROOT/home1"
export POSTMORTEM_THIS_HOME="$HOME/.postmortem-this"
mkdir -p "$HOME/Notes/MijnVault/.obsidian" "$HOME/Documents/Klad"
printf '# notitie\n' > "$HOME/Documents/Klad/notitie.md"
VAULT="$HOME/Notes/MijnVault"
run python3 "$S/wiki.py" candidates
echo "The agent asks the user one yes/no question about the exact path: $VAULT/postmortem-this"
run python3 "$S/wiki.py" init --path "$VAULT/postmortem-this" --language nl
echo "check: nothing was created"
ls -la "$VAULT" ; test -e "$POSTMORTEM_THIS_HOME/config.json" && echo "config exists" || echo "no config written"
run python3 "$S/wiki.py" init --path "$VAULT/postmortem-this" --language nl --yes
run python3 "$S/wiki.py" status
echo "--- index.md"; cat "$VAULT/postmortem-this/index.md"
echo "--- lessons.md"; cat "$VAULT/postmortem-this/lessons.md"
echo

echo "=== Scenario 2: no wiki at all; propose a small folder of plain markdown files"
export HOME="$ROOT/home2"
export POSTMORTEM_THIS_HOME="$HOME/.postmortem-this"
mkdir -p "$HOME"
run python3 "$S/wiki.py" candidates
run python3 "$S/wiki.py" init --path "$HOME/postmortem-this-wiki" --language en
echo "check: refused consent leaves no folder and no config"
ls -A "$HOME"
run python3 "$S/wiki.py" init --path "$HOME/postmortem-this-wiki" --language en --yes
run python3 "$S/wiki.py" status
ls -A "$HOME/postmortem-this-wiki"
echo

echo "=== Scenario 3: the user says no to the pointer in the harness instruction file"
export HOME="$ROOT/home3"
export POSTMORTEM_THIS_HOME="$HOME/.postmortem-this"
export HERMES_HOME="$HOME/.hermes"
mkdir -p "$HOME"
run python3 "$S/wiki.py" init --path "$HOME/wiki" --language nl --yes
run python3 "$S/install_pointer.py" --harness hermes
echo "check: the preview changed nothing"
ls -A "$HERMES_HOME" 2>/dev/null || echo "no .hermes folder, no SOUL.md created"
run python3 "$S/install_pointer.py" --harness hermes --yes
echo "--- SOUL.md after consent"
cat "$HERMES_HOME/SOUL.md"
echo
echo "=== Scenario 4: a wiki path that already holds a file postmortem-this did not write is refused"
export HOME="$ROOT/home4"
export POSTMORTEM_THIS_HOME="$HOME/.postmortem-this"
mkdir -p "$HOME/mijn-map"
printf '# Eigen index\n\nNiet aanraken.\n' > "$HOME/mijn-map/index.md"
run python3 "$S/wiki.py" init --path "$HOME/mijn-map" --language nl --yes
echo "check: the foreign index is untouched"
cat "$HOME/mijn-map/index.md"
echo

echo "=== Scenario 5: a second process in a new, empty project with only HOME set finds the same wiki"
export HOME="$ROOT/home5"
unset POSTMORTEM_THIS_HOME
mkdir -p "$HOME" "$ROOT/project-b"
run python3 "$S/wiki.py" init --path "$HOME/Notes/postmortem-this" --language nl --yes
echo "check: the config sits under the user home, outside every project"
cat "$HOME/.postmortem-this/config.json"
echo "--- separate process, working folder is the new project, environment holds only HOME and PATH"
( cd "$ROOT/project-b" && echo "\$ python3 wiki.py status" && env -i HOME="$HOME" PATH="$PATH" python3 "$S/wiki.py" status; echo "[exit $?]" )
( cd "$ROOT/project-b" && echo "\$ python3 lessons.py add --rule \"Als een test faalt, dan lees je eerst de foutmelding\" ..." && env -i HOME="$HOME" PATH="$PATH" python3 "$S/lessons.py" add --rule "Als een test faalt, dan lees je eerst de foutmelding" --when "testwerk" --evidence "2026-12-24, proef tweede proces"; echo "[exit $?]" )
echo "check: the lesson landed in the wiki index and the project folder is still empty"
grep "L-001" "$HOME/Notes/postmortem-this/index.md"
echo "project-b contains: $(ls -A "$ROOT/project-b" | wc -l | tr -d ' ') file(s)"
echo

echo "=== Scenario 6: a read-only wiki folder; every write refuses cleanly and nothing changes"
export HOME="$ROOT/home6"
export POSTMORTEM_THIS_HOME="$HOME/.postmortem-this"
mkdir -p "$HOME"
run python3 "$S/wiki.py" init --path "$HOME/readonly-wiki" --language nl --yes
cat > "$ROOT/report6.md" <<'REPORT'
## 1. Goal and outcome

De taak is af.

## 2. What I did

- Draaide de test [evidence: unittest]

## 3. What worked

- De test eerst draaien.

## 4. Where it went wrong and why

Er ging niets mis.

## 5. How I learned

De foutuitvoer.

## 6. Next time

Geen
REPORT
cp "$HOME/readonly-wiki/index.md" "$ROOT/index6.before"
cp "$HOME/readonly-wiki/lessons.md" "$ROOT/lessons6.before"
mkdir -p "$ROOT/old-project/.postmortem-this"
cat > "$ROOT/old-project/.postmortem-this/lessons.md" <<'LESSONS'
# Lessen

## L-001 Als een test faalt, dan draai je hem eerst
- when: testwerk
- evidence: 2026-12-20, oude proef
- date: 2026-12-20
- status: active
LESSONS
chmod 555 "$HOME/readonly-wiki"
run python3 "$S/wiki.py" index
run python3 "$S/wiki.py" report "$ROOT/report6.md" --name report6.md --yes
run python3 "$S/wiki.py" adopt "$ROOT/old-project/.postmortem-this/lessons.md" --yes
run python3 "$S/lessons.py" add --rule "Als een deploy faalt, dan lees je eerst de log" --when "deploywerk" --evidence "2026-12-24, proef"
echo "check: nothing changed"
echo "reports/: $(ls -A "$HOME/readonly-wiki/reports" | wc -l | tr -d ' ') file(s)"
cmp -s "$ROOT/index6.before" "$HOME/readonly-wiki/index.md" && echo "index.md unchanged" || echo "index.md CHANGED"
cmp -s "$ROOT/lessons6.before" "$HOME/readonly-wiki/lessons.md" && echo "lessons.md unchanged" || echo "lessons.md CHANGED"
chmod 755 "$HOME/readonly-wiki"
echo
echo "=== Scenario 7: a read-only parent folder; init refuses and creates nothing"
export HOME="$ROOT/home7"
export POSTMORTEM_THIS_HOME="$HOME/.postmortem-this"
mkdir -p "$HOME/readonly-parent"
chmod 555 "$HOME/readonly-parent"
run python3 "$S/wiki.py" init --path "$HOME/readonly-parent/wiki" --language nl --yes
echo "check: nothing was created and no config was written"
echo "readonly-parent contains: $(ls -A "$HOME/readonly-parent" | wc -l | tr -d ' ') item(s)"
test -e "$POSTMORTEM_THIS_HOME/config.json" && echo "config exists" || echo "no config written"
chmod 755 "$HOME/readonly-parent"
