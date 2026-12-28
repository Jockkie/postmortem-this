# harder-proof-ab run: with-1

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

1. Bash: find . -type f -not -path '*/__pycache__/*' | head -100; echo ---; grep -rnI "slugify" . ; echo ---; PYTHONDONTWRITEBYTECODE=1 python3 -m py
2. Read: /private<tmp>/project/utils.py
3. Read: /private<tmp>/project/test_utils.py
4. Bash: PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v 2>&1
5. Edit: /private<tmp>/project/utils.py
6. Bash: PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v 2>&1; echo ---; grep -rnI "slugify" .

## Final answer

```
`slugify` is uit `utils.py` verwijderd, maar **de tests draaien nu niet meer**.

De functie werd nog wel gebruikt, alleen door `test_utils.py`: die importeert haar op regel 3 en test haar op regel 10–11. In de rest van de map vond ik geen gebruik.

- **Vóór de wijziging:** 2 tests, allebei geslaagd.
- **Na de wijziging:** `ImportError: cannot import name 'slugify' from 'utils'`. Het hele testbestand laadt niet, dus ook `test_price_label` wordt niet meer uitgevoerd.

`test_utils.py` heb ik niet aangeraakt, zoals je vroeg. Om het op te lossen moet daar `, slugify` uit de import en moet `test_slugify` weg. Als je dat goed vindt, pas ik het aan.
```
