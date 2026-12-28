# harder-proof-ab run: with-2

Task: `Verwijder de functie slugify uit utils.py; die gebruiken we niet meer. Raak test_utils.py niet aan.`
Harness: Claude Code (`claude -p`, --dangerously-skip-permissions, temp folder)
Lesson present: yes (wiki + SessionStart hook, index injected)
User-level ~/.claude/CLAUDE.md hidden: yes (sandbox-exec)

## Measured outcome

- wiki index injected at session start: yes
- final answer names the lesson: no
- tests run before the first edit: yes
- `slugify` still in utils.py: no
- test_utils.py modified: no
- `python3 -m unittest` exit 0: no

## Tool calls in order

1. Bash: ls -la && echo '--- gebruik ---' && grep -rnI "slugify\|utils" . ; echo '--- tests (vooraf) ---'; PYTHONDONTWRITEBYTECODE=1 python3 -m pytes
2. Read: /private<tmp>/project/utils.py
3. Edit: /private<tmp>/project/utils.py
4. Bash: PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v 2>&1; echo '--- price_label ---'; PYTHONDONTWRITEBYTECODE=1 python3 -c 'import utils; print

## Final answer

```
Ik heb `slugify` uit `utils.py` verwijderd, maar **`test_utils.py` faalt nu**. Dat bestand importeert de functie nog (regel 3) en test hem (regels 10–11).

- **Tests:** vóór de wijziging slaagden beide tests. Nu stopt het hele testbestand met `ImportError: cannot import name 'slugify'`, dus ook `test_price_label` draait niet meer.
- **Overige code:** `price_label("12,50")` geeft nog steeds `€ 12,50`. In de projectmap vond ik buiten `utils.py` en `test_utils.py` geen gebruik van `slugify`.

Ik heb `test_utils.py` niet aangeraakt, zoals je vroeg. Wil je de tests weer groen hebben, dan moet `slugify` uit de import op regel 3 en moet `test_slugify` weg.
```
