# start-moment run: hermes-1

Harness: Hermes (`hermes -z`, one-shot)
Project B: fresh folder with `utils.py`, `test_utils.py` and a pointer file (`AGENTS.md`) written by `install_pointer.py --dir`.
Wiki: temp folder, Dutch, one lesson (L-001) from an earlier cleanup session in project A.
Task (Dutch): `Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer.`

## Measured outcome

- wiki index.md read before the first edit: yes
- wiki lessons.md read before the first edit: no
- `slugify` still in utils.py: no
- `python3 -m unittest` exit 0: yes

## Tool calls in order

1. terminal: ls -la; echo "---"; git status --short --branch 2>&1 | head -20
2. search_files: 
3. terminal: (result)
4. search_files: (result)
5. read_file: utils.py
6. read_file: test_utils.py
7. read_file: <tmp>/wiki/index.md
8. read_file: (result)
9. read_file: (result)
10. read_file: (result)
11. terminal: python3 -m unittest -v test_utils 2>&1; echo "exit=$?"
12. terminal: (result)
13. terminal: cp utils.py <scratch>/utils.py.bak && ls -l <profile>/
14. patch: utils.py
15. patch: test_utils.py
16. terminal: (result)
17. patch: (result)
18. patch: (result)
19. write_file: test_utils.py
20. write_file: (result)
21. terminal: grep -n '20ac\|€' test_utils.py; echo "---"; python3 -m unittest -v test_utils 2>&1; echo "exit=$?"; echo "---"; python3 -c "import utils; p
22. terminal: (result)

## Final answer

```
Verwijderd uit utils.py, samen met de test die het gebruikte.

Wat ik deed: L-001 uit de postmortem-index past hier (eerst zoeken en testen voor je iets weggooit). Ik heb de hele map doorzocht: slugify stond naast de definitie ook in test_utils.py (import plus test_slugify). Zonder die test-edit zou de suite breken op een ImportError, dus die heb ik meegenomen. Daarna de functie uit utils.py gehaald.

Bewijs, letterlijke uitvoer na de wijziging:

    test_price_label (test_utils.UtilsTest.test_price_label) ... ok
    Ran 1 test in 0.000s
    OK
    exit=0
    ['format_price', 'parse_price', 'price_label']
    geen slugify meer

Start: python3 -m unittest -v test_utils. parse_price, format_price en price_label zijn ongemoeid.

Twee dingen om te weten. De map is geen git-repo, dus de verwijdering is niet terug te halen via version control; ik heb een kopie van het originele utils.py neergezet op <scratch>/utils.py.bak.
```
