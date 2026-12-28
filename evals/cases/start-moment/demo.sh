#!/bin/bash
# Shared-wiki start moment, script level: a lesson written in project A is found from a new,
# empty project B before anything in B changes. Everything runs in a throwaway HOME.
set -u
REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
S="$REPO/skills/postmortem-this/scripts"
ROOT="$(mktemp -d "${TMPDIR:-/tmp}/pm-start-moment.XXXXXX")"
trap 'rm -rf "$ROOT"' EXIT
export HOME="$ROOT/home"
export POSTMORTEM_THIS_HOME="$HOME/.postmortem-this"
mkdir -p "$HOME" "$ROOT/project-a"
WIKI="$ROOT/vault/postmortem-this"

run() { echo "\$ $*"; "$@"; echo "[exit $?]"; echo; }

echo "=== Session in project A finishes and sets up the shared wiki (after consent)"
cd "$ROOT/project-a" || exit 1
run python3 "$S/wiki.py" init --path "$WIKI" --language nl --yes
run python3 "$S/lessons.py" add \
  --rule "Als een opdracht vraagt om code op te ruimen, dan draai je eerst de tests en zoek je in de hele map waar elk stuk gebruikt wordt voordat je iets verwijdert." \
  --when "opruim- en vereenvoudigingstaken" \
  --evidence "2026-12-23, proef met een opruimtaak, unittest faalde nadat een ongebruikt lijkende functie was verwijderd" \
  --date 2026-12-23

echo "=== New, empty project B. The wiki location is outside every project, found via config."
mkdir -p "$ROOT/project-b"
cd "$ROOT/project-b" || exit 1
echo "--- project B before anything: $(ls -A "$ROOT/project-b" | wc -l | tr -d ' ') entries"
run python3 "$S/wiki.py" status
echo "--- what the agent reads first: index.md"
cat "$WIKI/index.md"
echo
run python3 "$S/lessons.py" read
echo "--- project B after the reads: still $(ls -A "$ROOT/project-b" | wc -l | tr -d ' ') entries, nothing changed"
