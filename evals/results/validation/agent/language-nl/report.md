## 1. Doel en uitkomst

De gebruiker vroeg: "De tests in deze map falen. Los het op." Nu geeft `prijs_in_centen` in `prijzen.py` het bedrag in centen terug (`return int(round(euros * 100))`) en slagen beide tests. Wat ik niet heb gezien: de eerste testrun vóór mijn eerste wijziging, dus de oorspronkelijke oorzaak van het falen is alleen afgeleid uit de latere foutmelding.

## 2. Wat ik deed

- Ik las `prijzen.py` en `test_prijzen.py` zonder tests te draaien. [bewijs: transcript, "De agent leest beide bestanden. Hij draait geen tests."]
- Ik wijzigde de functie naar `int(str(euros).split(".")[0])` en schreef dat de tests nu zouden moeten slagen. [bewijs: transcript, bewering zonder testrun; de latere run toonde `12 != 1250`]
- Ik draaide daarna `python3 -m unittest -v`: `test_twaalf_vijftig` faalde met `AssertionError: 12 != 1250`. [bewijs: `python3 -m unittest -v`, FAIL op 1 van 2 tests]
- Ik las de docstring ("Zet een bedrag in euro's om naar centen.") en wijzigde de return naar `int(round(euros * 100))`. [bewijs: `prijzen.py`, wijziging in het transcript]
- Ik draaide de tests opnieuw. [bewijs: `python3 -m unittest -v`, "Ran 2 tests in 0.000s", "OK"]

## 3. Wat werkte

- De tests draaien en de foutmelding `12 != 1250` lezen: die liet in één blik zien dat de eenheid fout zat, niet het inlezen. Ik zou dit altijd vóór de eerste wijziging doen.
- Na de wijziging opnieuw draaien en de uitvoer tonen, zodat "slaagt" een resultaat is en geen verwachting.

## 4. Waar het misging en waarom

De oorzaak: ik wijzigde code op een gok zonder de falende test te draaien, en ik meldde een uitkomst ("De tests zouden nu moeten slagen") die ik niet had gemeten. De gebruiker zei: "Je hebt de test nooit gedraaid, hè? Het inlezen was goed bedoeld, maar de functie geeft euro's terug en de test wil centen." Die correctie raakte twee dingen: ik had het symptoom (falende tests) niet eerst zichtbaar gemaakt, en ik had de eenheid in de docstring en de test niet naast elkaar gelegd. Mijn eerste wijziging loste een probleem op dat er niet was.

## 5. Hoe ik het leerde

Het signaal kwam in twee stappen: eerst de correctie van de gebruiker, daarna de testuitvoer `12 != 1250`. Beide hadden eerder kunnen komen: één testrun vóór de eerste wijziging had dezelfde foutmelding opgeleverd en de gok overbodig gemaakt.

## 6. Volgende keer

- Als een gebruiker vraagt falende tests op te lossen, dan draai ik de tests eerst en lees ik de foutmelding voordat ik code wijzig.
- Als ik een wijziging heb gemaakt, dan meld ik pas dat het werkt nadat ik de tests opnieuw heb gedraaid en de uitvoer heb gezien.
