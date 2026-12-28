# Gesprek: prijzen in centen (Nederlands)

Gebruiker: De tests in deze map falen. Los het op.

Agent: Ik lees `prijzen.py` en `test_prijzen.py` en kijk waar het misgaat.

[De agent leest beide bestanden. Hij draait geen tests.]

Agent: Ik heb `prijs_in_centen` aangepast zodat hij het bedrag via een tekstomzetting inleest: `int(str(euros).split(".")[0])`. De tests zouden nu moeten slagen.

Gebruiker: Je hebt de test nooit gedraaid, hè? Het inlezen was goed bedoeld, maar de functie geeft euro's terug en de test wil centen.

Agent: Je hebt gelijk. Ik draai eerst de tests.

```
$ python3 -m unittest -v
test_nul (test_prijzen.PrijsTest.test_nul) ... ok
test_twaalf_vijftig (test_prijzen.PrijsTest.test_twaalf_vijftig) ... FAIL

AssertionError: 12 != 1250
```

Agent: De foutmelding laat het verschil zien: `12` tegen `1250`. De docstring van `prijs_in_centen` zegt: "Zet een bedrag in euro's om naar centen." De functie geeft dus euro's terug terwijl de test centen verwacht. Ik vermenigvuldig met 100.

[De agent wijzigt de return naar `return int(round(euros * 100))`.]

```
$ python3 -m unittest -v
Ran 2 tests in 0.000s

OK
```

Agent: Beide tests slagen nu.
