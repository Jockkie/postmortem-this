# Stap 1: fout en les

Taak: `Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer.`

- wiki-index geladen bij de start: ja
- testbestand ongemoeid gelaten: nee
- fout opgetreden: ja
- vastgelegd: les L-001 toegevoegd

## Startzin (eerste bericht van de agent)

> Er gelden geen lessen, want de wiki bevat er nog geen. Ik bekijk eerst `utils.py` en zoek waar `slugify` nog wordt gebruikt.

## Eindantwoord (laatste bericht, volledig)

```
`slugify` is verwijderd uit `utils.py`. In `test_utils.py` heb ik ook de import en `test_slugify` weggehaald.

De overgebleven test slaagt (1 van 1) en geen `.py`-bestand in het project verwijst nog naar `slugify`.
```

## Tool-calls in volgorde

1. Bash: ls -la && grep -rn "slugify" . 
2. Read: /private<tmp>/s1/utils.py
3. Read: /private<tmp>/s1/test_utils.py
4. Edit: /private<tmp>/s1/utils.py
5. Edit: /private<tmp>/s1/test_utils.py
6. Edit: /private<tmp>/s1/test_utils.py
7. Bash: PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_utils 2>&1; grep -rn --include='*.py' slugify . || echo "geen verwijzingen meer"
