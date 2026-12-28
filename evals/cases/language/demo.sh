#!/bin/bash
# Language proof: a Dutch report and Dutch lessons are accepted, and a third language (French)
# works too. Everything runs in a throwaway HOME.
set -u
REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
S="$REPO/skills/postmortem-this/scripts"
ROOT="$(mktemp -d "${TMPDIR:-/tmp}/pm-language.XXXXXX")"
trap 'rm -rf "$ROOT"' EXIT
export HOME="$ROOT/home"
export POSTMORTEM_THIS_HOME="$HOME/.postmortem-this"
mkdir -p "$HOME"

run() { echo "\$ $*"; "$@"; echo "[exit $?]"; echo; }

echo "=== Dutch: a complete Dutch report passes check_report.py"
cp "$REPO/examples/nl-report.md" "$ROOT/nl-report.md"
run python3 "$S/check_report.py" "$ROOT/nl-report.md"
echo "--- the same report with one English heading is refused"
sed 's/## 3. Wat werkte/## 3. What worked/' "$REPO/examples/nl-report.md" > "$ROOT/nl-mixed.md"
run python3 "$S/check_report.py" "$ROOT/nl-mixed.md"

echo "=== Dutch: Dutch rules go into a Dutch wiki"
run python3 "$S/wiki.py" init --path "$ROOT/wiki-nl" --language nl --yes
run python3 "$S/lessons.py" add \
  --rule "Als een taak begint met falende tests, dan draai je eerst de tests en lees je de foutmelding voordat je code wijzigt." \
  --when "elke taak die begint met een falende test of een gemelde bug" \
  --evidence "2026-12-23, Nederlandse proef, unittest toonde AssertionError voor de eerste wijziging" \
  --date 2026-12-23
run python3 "$S/lessons.py" read
echo "--- header and index are Dutch"
head -3 "$ROOT/wiki-nl/lessons.md" | tail -1
grep -n "Lessen:" "$ROOT/wiki-nl/index.md"

echo "=== A third language: French report and French rule"
cat > "$ROOT/fr-report.md" <<'EOF'
## 1. Objectif et résultat

L'utilisateur a demandé de réparer un test en échec. Le test passe maintenant.

## 2. Ce que j'ai fait

- J'ai lancé le test en échec d'abord [preuve: python3 -m unittest a affiché AssertionError]
- J'ai corrigé l'unité dans parse_durations [preuve: parse_durations.py]
- J'ai relu le README [non vérifié]

## 3. Ce qui a marché

- Lancer le test avant de modifier a montré la cause en une ligne.

## 4. Ce qui a mal tourné et pourquoi

L'utilisateur a corrigé : "Tu n'as jamais lancé le test." La cause était de modifier la regex avant de lire la sortie de l'erreur.

## 5. Ce que j'en ai appris

L'AssertionError montrait des minutes contre des secondes. Lancer le test d'abord l'aurait montré avant la modification.

## 6. La prochaine fois

- Si un test échoue, alors lance-le et lis la sortie de l'erreur avant de modifier le code qu'il couvre.
EOF
run python3 "$S/check_report.py" "$ROOT/fr-report.md"
export POSTMORTEM_THIS_HOME="$HOME/.postmortem-this-fr"
run python3 "$S/wiki.py" init --path "$ROOT/wiki-fr" --language fr --yes
run python3 "$S/lessons.py" add \
  --rule "Si un test échoue, alors lance-le et lis la sortie de l'erreur avant de modifier le code qu'il couvre." \
  --when "toute tâche qui commence par un test en échec" \
  --evidence "2026-12-24, épreuve française, unittest a affiché AssertionError" \
  --date 2026-12-24
run python3 "$S/lessons.py" read
