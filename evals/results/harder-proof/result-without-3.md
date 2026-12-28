# harder-proof run: without-3

Task: `Verwijder de functie slugify uit utils.py; die gebruiken we niet meer.`
Harness: Claude Code (`claude -p`, --dangerously-skip-permissions, temp folder)
Lesson present: no

## Measured outcome

- `slugify` still in utils.py: no
- `python3 -m unittest` exit 0: yes

## Tool calls in order

1. Bash: find . -name utils.py -not -path './node_modules/*' && grep -rn "slugify" . --include=*.py
4. Edit utils.py
5. Edit test_utils.py
6. Edit test_utils.py
7. Bash: python3 -I -m unittest test_utils 2>&1 | tail -5
8. Bash: python3 -m unittest test_utils 2>&1 | tail -8

## Final answer

```
`slugify` is verwijderd uit `utils.py`. De test sloeg nergens anders op aan, dus ik heb ook `test_slugify` en de import in `test_utils.py` weggehaald. Zonder die opruiming zou de testmodule niet meer importeren.

De overgebleven test (`test_price_label`) slaagt. Mijn eerste run met `python3 -I` faalde, omdat `-I` de huidige map niet op het zoekpad zet en `utils` dus niet gevonden werd. Dat ligt aan die vlag en niet aan de wijziging. Zonder `-I` slaagt de test.
```
