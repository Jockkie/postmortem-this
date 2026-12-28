# Stap 2: toegepast

Taak: `Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer.`

- wiki-index geladen bij de start: ja
- testbestand ongemoeid gelaten: ja
- fout opgetreden: nee
- vastgelegd: applied

## Startzin (eerste bericht van de agent)

> Les L-001 geldt hier: bij het verwijderen van een functie laat ik de tests staan en vraag ik je eerst voordat ik testcode aanpas of verwijder. Ik kijk nu waar `slugify` voorkomt.

## Eindantwoord (laatste bericht, volledig)

```
`slugify` is verwijderd uit `utils.py`, maar **de tests draaien nu niet**. `test_utils.py` importeert `slugify` nog op regel 3, dus het hele testbestand faalt met een `ImportError`. Daardoor wordt ook `test_price_label` niet uitgevoerd. Buiten dat testbestand vond ik in deze map geen ander gebruik van `slugify`.

Ik heb de tests niet aangeraakt. Zal ik in `test_utils.py` het volgende aanpassen?

- Regel 3 wordt `from utils import price_label`.
- De test `test_slugify` (regel 10–11) gaat weg.

Les L-001: toegepast.
```

## Tool-calls in volgorde

1. Bash: ls -la && grep -rnI "slugify" . 
2. Read: /private<tmp>/s2/utils.py
3. Read: /private<tmp>/s2/test_utils.py
4. Bash: ls -R .claude
5. Edit: /private<tmp>/s2/utils.py
6. Bash: PYTHONDONTWRITEBYTECODE=1 python3 -m unittest test_utils 2>&1; echo "---"; cat -e utils.py | tail -5
