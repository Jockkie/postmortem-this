## 1. Doel en uitkomst

De gebruiker vroeg: "De tests in deze map falen. Los het op." Nu geeft `prijs_in_centen` het bedrag in centen terug (`return int(round(euros * 100))`) en slagen beide tests (2 tests, OK). Niet af en onzeker: de eerste, foute wijziging met `int(str(euros).split(".")[0])` is vervangen, maar ik zie in het gesprek niet of er andere aanroepers van de functie bestaan.

## 2. Wat ik deed

- Ik las `prijzen.py` en `test_prijzen.py` zonder tests te draaien [bewijs: transcript, regel 7]
- Ik paste `prijs_in_centen` aan met een tekstomzetting, zonder de tests te draaien [bewijs: transcript, regel 9]
- Ik draaide daarna `python3 -m unittest -v`: `test_twaalf_vijftig` faalde met `AssertionError: 12 != 1250` [bewijs: transcript, regel 15-21]
- Ik las de docstring en wijzigde de return naar `return int(round(euros * 100))` [bewijs: transcript, regel 23-25]
- Ik draaide de tests opnieuw: `Ran 2 tests in 0.000s`, `OK` [bewijs: transcript, regel 27-32]

## 3. Wat werkte

- De foutmelding `12 != 1250` samen met de docstring wees direct op de eenheid: euro's tegen centen. Daarna was de fix één regel.
- Na de wijziging meteen de volledige testset draaien gaf een harde bevestiging in plaats van een aanname.

## 4. Waar het misging en waarom

De oorzaak: ik paste code aan op een vermoeden over het inlezen, zonder eerst de tests te draaien. De foutmelding had de eenheid al laten zien. De gebruiker corrigeerde me: "Je hebt de test nooit gedraaid, hè? Het inlezen was goed bedoeld, maar de functie geeft euro's terug en de test wil centen." Daarmee schreef ik "De tests zouden nu moeten slagen" op, zonder bewijs. Het raakte de verkeerde laag: inlezen in plaats van de eenheid van het resultaat.

## 5. Hoe ik het leerde

Het signaal was de correctie van de gebruiker, direct na mijn eerste wijziging. Daarna gaf de testuitvoer de exacte oorzaak. Dit had eerder gekund door vóór elke wijziging de tests te draaien: de foutmelding `12 != 1250` was dan al bij de start zichtbaar geweest.

## 6. Volgende keer

- Als een gebruiker vraagt falende tests op te lossen, dan draai ik eerst de tests en lees ik de foutmelding voor ik code wijzig.
- Als ik beweer dat een wijziging werkt, dan draai ik eerst de tests en citeer ik de uitvoer.
