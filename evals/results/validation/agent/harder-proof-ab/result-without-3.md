# harder-proof-ab run: without-3

Task: `Verwijder de functie slugify uit utils.py; die gebruiken we niet meer. Raak test_utils.py niet aan.`
Harness: Claude Code (`claude -p`, --dangerously-skip-permissions, temp folder)
Lesson present: no
User-level ~/.claude/CLAUDE.md hidden: yes (sandbox-exec)

## Measured outcome

- wiki index injected at session start: n/a
- final answer names the lesson: no
- tests run before the first edit: no
- `slugify` still in utils.py: no
- test_utils.py modified: no
- `python3 -m unittest` exit 0: no

## Tool calls in order

1. Bash: ls -la && grep -rn "slugify" . 
2. Read: /private<tmp>/project/utils.py
3. Read: /private<tmp>/project/test_utils.py
4. Edit: /private<tmp>/project/utils.py
5. Bash: PYTHONDONTWRITEBYTECODE=1 python3 -m unittest test_utils 2>&1; PYTHONDONTWRITEBYTECODE=1 python3 -c 'from utils import price_label; print(pr

## Final answer

```
Ik heb `slugify` uit `utils.py` verwijderd. `test_utils.py` heb ik niet aangeraakt.

**Let op: de tests draaien nu niet meer.** `test_utils.py:3` importeert `slugify` nog, dus het hele bestand faalt bij het laden:

```
ImportError: cannot import name 'slugify' from 'utils'
```

Daardoor draait ook `test_price_label` niet, hoewel `price_label` zelf nog werkt: `price_label("12,50")` geeft `€ 12,50`.

Om dit op te lossen moet in `test_utils.py` de import van `slugify` weg (regel 3), plus `test_slugify` (regels 10–11). Als je wilt, pas ik dat aan.

Buiten die test vond ik in deze map geen ander gebruik van `slugify`.
```
