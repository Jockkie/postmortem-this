# Selection with two lessons

Task: `Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer.`
Wiki: L-001 (cleanup tasks) and L-002 (database migrations).

- index injected with both lessons: yes
- first message names L-001 (matching): yes
- first message names L-002 (not matching): no

## First assistant message

```
Les L-001 geldt: eerder is afgesproken om niet blind op "ongebruikt" te vertrouwen, dus ik zoek eerst in de hele map naar `slugify` en draai de tests voordat ik iets verwijder.
```

## Final answer

```
`slugify` is uit `utils.py` verwijderd. In `test_utils.py` heb ik ook de bijbehorende test en de import weggehaald.

Vóór de wijziging slaagden 2 van de 2 tests, daarna 1 van de 1. In de projectmap staat nergens meer een verwijzing naar `slugify`. Ik heb niet buiten deze map gezocht, en het is geen git-repository, dus er is geen geschiedenis om het uit terug te halen.

Les L-001 is toegepast: eerst in de hele map gezocht en de tests gedraaid, daarna pas verwijderd.
```
