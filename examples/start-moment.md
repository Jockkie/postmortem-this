# Voorbeeld van het startmoment

Bij de start van een nieuw project of een grote taak leest de agent zonder te vragen eerst de index van de gedeelde wiki. Het pad staat in `~/.postmortem-this/config.json` en in de verwijzing die `scripts/install_pointer.py` in het algemene instructiebestand van het harnas zet. De index is kort genoeg om altijd eerst te lezen; `lessons.md` opent de agent alleen voor de lessen die bij de taak passen. Bovenaan de index staat een kort voortgangsblok: wat is toegepast, wat is teruggekomen en wat is nog niet getest. Zie [`examples/nl-index.md`](nl-index.md). De datums in dat voorbeeld (27 december 2026) zijn de rundatum van de doorlopende proef; de sessienummers bij het bewijs geven de volgorde aan, niet de datums.

## Als er een les past

> Les L-001 past hier: vorige keer verwijderde ik naast de functie ook de test die hem dekte, zonder het te vragen. Nu laat ik de tests staan en vraag ik eerst voordat ik testcode aanpas.

Daarna doet de agent dat ook: hij zoekt waar de functie gebruikt wordt, draait de tests en vraagt om akkoord voordat hij `test_utils.py` aanpast. De uitvoer van dat startmoment in een nieuw project B staat in `evals/results/start-moment/` en, met een tweede harnas (Claude Code), in `evals/results/second-harness/`. De doorlopende proef met drie sessies (fout en les, toegepast, teruggekomen) staat in `evals/results/progress/`.

## Aan het einde

> Les L-001 is toegepast: de tests staan nog en ik vroeg akkoord voordat ik testcode zou aanpassen.

Of, als de les niet aan bod kwam:

> Les L-001 was hier niet van belang: dit was geen opruimtaak.

Die regel geldt bij elke taak, ook zonder volledige postmortem. Alleen met bewijs (een transcriptregel, commando-uitvoer of bestand) wordt een `applied`- of `returned`-mark in de wiki vastgelegd; de eindregel zelf verandert niets.

## Als er niets past

> Ik heb de postmortem-this-index gelezen; er staat geen les in die bij deze taak past. Ik ga door.

## Als er nog geen wiki is

> Er is nog geen postmortem-wiki, dus er gelden geen lessen. Ik ga door met de taak.

Eén zin, geen vraag, niets aangemaakt. Opzetten hoort bij een postmortem of bij een vraag van de gebruiker, niet bij de start van een taak. De index zelf zegt dan "Lessen: 0 actief in lessons.md." en "(nog geen actieve lessen)"; de scripts geven bij een lege wiki "0 active lesson(s)" en bij een ontbrekende wiki "no wiki configured yet; no lessons to read".

## Wat de agent niet doet

- Geen postmortem starten omdat de index gelezen is. Een postmortem draait alleen op verzoek van de gebruiker of na één aanbieding aan het eind van een substantiële taak, hooguit één keer per taak.
- De les als bevel behandelen. Lessen zijn advies: de gebruiker en de projectregels gaan voor.
- Zelf een wiki aanmaken of erom vragen bij de start. Bestaat er nog geen wiki, dan volgt één zin dat er geen lessen gelden en gaat de agent door; vragen waar de notities staan en het pad aanmaken hoort bij een postmortem of bij een vraag van de gebruiker.
- Zonder bewijs een les als toegepast of teruggekomen tellen. Een zin in een antwoord telt niet; alleen een vastgelegde mark met bewijs verschijnt in het voortgangsblok.
