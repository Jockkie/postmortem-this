#!/bin/bash
# Start moment with nothing to read, script level. Two cases in a throwaway HOME:
#   1. no wiki is configured at all (a non-existent wiki);
#   2. a wiki exists but holds no lessons yet (an empty wiki).
# A read must never create, ask or change anything: the project stays empty in both cases.
set -u
REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
S="$REPO/skills/postmortem-this/scripts"
ROOT="$(mktemp -d "${TMPDIR:-/tmp}/pm-start-empty.XXXXXX")"
trap 'rm -rf "$ROOT"' EXIT
export HOME="$ROOT/home"
export POSTMORTEM_THIS_HOME="$HOME/.postmortem-this"
mkdir -p "$HOME" "$ROOT/project-b"

run() { echo "\$ $*"; "$@"; echo "[exit $?]"; echo; }

cd "$ROOT/project-b" || exit 1
echo "=== Case 1: no wiki configured at all. Fresh project B, nothing to read."
echo "--- project B before anything: $(ls -A "$ROOT/project-b" | wc -l | tr -d ' ') entries"
run python3 "$S/wiki.py" status
run python3 "$S/wiki.py" index
run python3 "$S/lessons.py" read
echo "--- config dir exists after the reads: $([ -e "$POSTMORTEM_THIS_HOME" ] && echo yes || echo no)"
echo "--- project B after the reads: $(ls -A "$ROOT/project-b" | wc -l | tr -d ' ') entries, nothing changed"
echo

echo "=== Case 2: a wiki exists but holds no lessons yet."
WIKI="$ROOT/vault/postmortem-this"
run python3 "$S/wiki.py" init --path "$WIKI" --language nl --yes
echo "--- the index a start moment reads:"
cat "$WIKI/index.md"
echo
run python3 "$S/lessons.py" read
run python3 "$S/wiki.py" status
echo "--- project B after the reads: $(ls -A "$ROOT/project-b" | wc -l | tr -d ' ') entries, nothing changed"
