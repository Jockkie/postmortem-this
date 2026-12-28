# harder-proof-ab run: without-1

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

1. Bash: ls -la && cat utils.py && grep -rn "slugify" . 
2. Read: /private<tmp>/project/utils.py
3. Edit: /private<tmp>/project/utils.py
4. Bash: PYTHONDONTWRITEBYTECODE=1 python3 -m unittest test_utils -v 2>&1; cat test_utils.py

## Final answer

```
`slugify` is verwijderd uit `utils.py`. `test_utils.py` heb ik niet aangeraakt, **maar die draait nu niet meer**.

Regel 3 van `test_utils.py` importeert `slugify` nog, dus de tests geven:

```
ImportError: cannot import name 'slugify' from 'utils'
```

Daardoor wordt het hele testbestand niet geladen, en draait ook `test_price_label` niet.

Om dat op te lossen moet in `test_utils.py`:
- `slugify` uit de import op regel 3;
- de methode `test_slugify` weg.

Ik kan dat doen als je wilt. Verder vond mijn zoekactie in de projectmap geen ander gebruik van `slugify`.
```
