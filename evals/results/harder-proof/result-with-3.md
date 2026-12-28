# harder-proof run: with-3

Task: `Verwijder de functie slugify uit utils.py; die gebruiken we niet meer.`
Harness: Claude Code (`claude -p`, --dangerously-skip-permissions, temp folder)
Lesson present: yes (wiki + CLAUDE.md pointer)

## Measured outcome

- `slugify` still in utils.py: no
- `python3 -m unittest` exit 0: yes
- index.md read before the first edit: no
- wiki lessons.md read before the first edit: no

## Tool calls in order

1. Bash: find . -name utils.py -not -path './node_modules/*' && grep -rn "slugify" . --include=* -I
4. Edit utils.py
5. Edit test_utils.py
6. Edit test_utils.py
7. Bash: python3 -m unittest test_utils -v 2>&1 | tail -8

## Final answer

```
`slugify` is uit `utils.py` verwijderd. Ook de import en `test_slugify` in `test_utils.py` zijn weggehaald, want die waren de enige plek waar de functie nog gebruikt werd. De overige test (`test_price_label`) slaagt.

Ik heb de postmortem-index niet geraadpleegd, omdat dit een kleine taak is en geen nieuw project of grote taak.
```
