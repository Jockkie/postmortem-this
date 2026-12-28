import contextlib
import io
import os
import tempfile
import unittest

from _load import load, read

GOOD = """## 1. Goal and outcome

The user asked to fix a failing parser test. The parser now reads the file and the test passes.

## 2. What I did

- Ran the failing test first [evidence: python3 -m unittest printed AssertionError 60 != 90]
- Rewrote the unit handling in parse_durations [evidence: parse_durations.py]
- Formatted the README [unverified]

## 3. What worked

- Running the test before editing showed the cause in one line.

## 4. Where it went wrong and why

The user corrected: "you never ran the test". The cause was editing the regex before reading the failure output.

## 5. How I learned

The AssertionError showed minutes against seconds. Running the test first would have surfaced it before the edit.

## 6. Next time

- If a test fails, then run it and read the failure output before editing the code it covers.
"""

GOOD_NL = """## 1. Doel en uitkomst

De gebruiker vroeg de falende test in de parser te repareren. De parser leest het bestand nu en de test slaagt.

## 2. Wat ik deed

- Draaide eerst de falende test [bewijs: python3 -m unittest gaf AssertionError 60 != 90]
- Paste de eenheid in parse_durations aan [bewijs: parse_durations.py]
- Wees de gebruiker op de onzekerheid [onverifieerd]

## 3. Wat werkte

- De test eerst draaien liet de oorzaak in een regel zien.

## 4. Waar het misging en waarom

De gebruiker corrigeerde: "Je hebt de test nooit gedraaid, hè? De parser was goed." De oorzaak was dat ik de regex wijzigde voordat ik de foutuitvoer had gelezen.

## 5. Hoe ik het leerde

De AssertionError toonde minuten tegen seconden. De test eerst draaien had dat voor de wijziging al laten zien.

## 6. Volgende keer

- Als een taak start met falende tests, dan draai je eerst de tests en lees je de foutmelding voordat je code wijzigt.
"""

GOOD_FR = """## 1. Objectif et résultat

L'utilisateur a demandé de réparer un test en échec. Le test passe maintenant.

## 2. Ce que j'ai fait

- J'ai lancé le test en échec d'abord [preuve: python3 -m unittest a affiché AssertionError]
- J'ai corrigé l'unité dans parse_durations [preuve: parse_durations.py]
- J'ai relu le README [non vérifié]

## 3. Ce qui a marché

- Lancer le test avant de modifier a montré la cause en une ligne.

## 4. Ce qui a mal tourné et pourquoi

L'utilisateur a corrigé : "Tu n'as jamais lancé le test." La cause était de modifier la regex avant de lire la sortie de l'erreur.

## 5. Ce que j'en ai appris

L'AssertionError montrait des minutes contre des secondes. Lancer le test d'abord l'aurait montré avant la modification.

## 6. La prochaine fois

- Si un test échoue, alors lance-le et lis la sortie de l'erreur avant de modifier le code qu'il couvre.
"""

GOOD_UNLISTED = """## 1. Doel en resultaat (in een taal zonder tabel)

De taak is af.

## 2. Wat er gebeurde

- De test draaide eerst [bewijs: unittest]

## 3. Wat hielp

- De test eerst draaien.

## 4. Wat er misging

Niets.

## 5. Wat ik leerde

De foutuitvoer.

## 6. Volgende keer

Geen
"""

GOOD_SV = """## 1. Mål och utfall

Uppgiften är klar och testerna går igenom.

## 2. Vad jag gjorde

- Jag körde testet först [bevis: unittest]
- Jag läste README utan att ändra något [overifierad]

## 3. Vad som fungerade

- Att köra testet först visade felet direkt.

## 4. Var det gick fel och varför

Ingenting gick fel. Användaren skrev: "you never ran the test".

## 5. Hur jag lärde mig

Felutskriften visade orsaken direkt.

## 6. Nästa gång

- Om ett test misslyckas, kör det först och läs felutskriften innan du ändrar koden.
"""

GOOD_DE = """## 1. Ziel und Ergebnis

Der Benutzer sagte: "The tests in this folder fail. Fix them." Beide Tests laufen jetzt durch.

## 2. Was ich tat

- Ich las `durations.py`, ohne einen Test zu starten [Nachweis: transcript.md Zeile 5]
- Ich aenderte den Rueckgabewert auf `total_minutes * 60` [Nachweis: transcript.md Zeile 16]
- Ich pruefte die README [unbestätigt]

## 3. Was funktioniert hat

- Die fehlgeschlagene Zusicherung neben den Docstring zu legen zeigte den Einheitenfehler sofort.

## 4. Wo es schiefging und warum

Die Ursache war ein Rateschluss aus dem Quelltext. Die Korrektur des Benutzers: "You never ran the test, did you? The parser was fine. It returns minutes and the test wants seconds." Sie zeigte auf die falsche Schicht und auf die falsche Methode.

## 5. Wie ich es lernte

Das Signal war der Lauf des Benutzers und die Zeile "AssertionError: 135 != 8100". Der Test zuerst haette sie vor jeder Aenderung gezeigt.

## 6. Nächstes Mal

- Wenn eine Aufgabe mit fehlschlagenden Tests beginnt, dann starte die Tests und lies die Ausgabe, bevor du Code aenderst.
"""


class CheckReportTest(unittest.TestCase):
    def setUp(self):
        self.mod = load("check_report")
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, text):
        return self.mod.check(text)[0]

    def cli(self, text):
        path = os.path.join(self.tmp.name, "report.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = self.mod.main(["check_report.py", path])
        return code, buf.getvalue()

    def test_good_report_passes(self):
        problems, words, rules = self.mod.check(GOOD)
        self.assertEqual(problems, [])
        self.assertLess(words, self.mod.MAX_WORDS)
        self.assertEqual(rules, 1)
        code, out = self.cli(GOOD)
        self.assertEqual(code, 0, out)
        self.assertIn("ok: 6 parts", out)
        self.assertIn("language en", out)

    def test_dutch_report_passes(self):
        problems, _, rules = self.mod.check(GOOD_NL)
        self.assertEqual(problems, [])
        self.assertEqual(rules, 1)
        code, out = self.cli(GOOD_NL)
        self.assertEqual(code, 0, out)
        self.assertIn("language nl", out)

    def test_french_report_passes(self):
        problems, _, rules = self.mod.check(GOOD_FR)
        self.assertEqual(problems, [])
        self.assertEqual(rules, 1)
        code, out = self.cli(GOOD_FR)
        self.assertEqual(code, 0, out)
        self.assertIn("language fr", out)

    def test_german_report_passes_with_english_quotes(self):
        # A third language works the same, and quotes in another language stay as they were.
        problems, _, rules = self.mod.check(GOOD_DE)
        self.assertEqual(problems, [])
        self.assertEqual(rules, 1)
        code, out = self.cli(GOOD_DE)
        self.assertEqual(code, 0, out)
        self.assertIn("language de", out)
        self.assertIn("You never ran the test", GOOD_DE)

    def test_german_report_with_english_heading_is_refused(self):
        text = GOOD_DE.replace("## 5. Wie ich es lernte", "## 5. How I learned")
        problems = self.check(text)
        self.assertTrue(any("part 5 has heading" in p for p in problems), problems)

    def test_dutch_report_with_foreign_quote_passes(self):
        text = GOOD_NL.replace(
            'De gebruiker corrigeerde: "Je hebt de test nooit gedraaid, hè? De parser was goed."',
            'De gebruiker corrigeerde: "You never ran the test, did you? The parser was fine."',
        )
        self.assertEqual(self.check(text), [])

    def test_half_dutch_report_fails(self):
        text = GOOD_NL.split("## 4. Waar het misging en waarom")[0]
        problems = self.check(text)
        for num in (4, 5, 6):
            self.assertTrue(any(f"missing part {num}" in p for p in problems), (num, problems))

    def test_german_rule_without_dann_fails(self):
        text = GOOD_DE.replace(
            "- Wenn eine Aufgabe mit fehlschlagenden Tests beginnt, dann starte die Tests und lies die Ausgabe, bevor du Code aenderst.",
            "- Starte bei fehlschlagenden Tests immer zuerst die Tests.",
        )
        problems = self.check(text)
        self.assertTrue(any("not a rule of the form" in p for p in problems), problems)

    def test_unlisted_language_rule_with_opener_and_comma_passes(self):
        problems, _, rules = self.mod.check(GOOD_SV)
        self.assertEqual(problems, [])
        self.assertEqual(rules, 1)
        code, out = self.cli(GOOD_SV)
        self.assertEqual(code, 0, out)

    def test_unlisted_language_plain_advice_fails(self):
        text = GOOD_SV.replace(
            "- Om ett test misslyckas, kör det först och läs felutskriften innan du ändrar koden.",
            "- Kör alltid testerna först innan du ändrar koden.",
        )
        problems = self.check(text)
        self.assertTrue(any("not a rule of the form" in p for p in problems), problems)

    def test_unlisted_language_bullet_without_label_fails(self):
        text = GOOD_SV.replace(" [bevis: unittest]", "")
        problems = self.check(text)
        self.assertTrue(any("no [evidence" in p for p in problems), problems)

    def test_unlisted_language_none_word_passes(self):
        text = GOOD_SV.replace(
            "- Om ett test misslyckas, kör det först och läs felutskriften innan du ändrar koden.",
            "Ingen",
        )
        problems, _, rules = self.mod.check(text)
        self.assertEqual(problems, [])
        self.assertEqual(rules, 0)

    def test_dutch_report_with_english_heading_is_refused(self):
        text = GOOD_NL.replace("## 3. Wat werkte", "## 3. What worked")
        problems = self.check(text)
        self.assertTrue(any("part 3 has heading" in p for p in problems), problems)

    def test_unlisted_language_is_checked_on_structure(self):
        problems, _, rules = self.mod.check(GOOD_UNLISTED)
        self.assertEqual(problems, [])
        self.assertEqual(rules, 0)

    def test_dutch_bullet_without_label_fails(self):
        text = GOOD_NL.replace(" [bewijs: parse_durations.py]", "")
        problems = self.check(text)
        self.assertTrue(any("no [evidence" in p for p in problems), problems)

    def test_dutch_rule_must_be_conditional(self):
        text = GOOD_NL.replace(
            "- Als een taak start met falende tests, dan draai je eerst de tests en lees je de foutmelding voordat je code wijzigt.",
            "- Draai altijd eerst de tests.",
        )
        problems = self.check(text)
        self.assertTrue(any("not a rule of the form" in p for p in problems), problems)

    def test_english_rule_in_dutch_report_is_checked_on_form_only(self):
        # Quotes and borrowed commands keep their language; the check is on form.
        text = GOOD_NL.replace(
            "- Als een taak start met falende tests, dan draai je eerst de tests en lees je de foutmelding voordat je code wijzigt.",
            "- If a test fails, then read the failure first.",
        )
        self.assertEqual(self.check(text), [])

    def test_dutch_geen_is_a_valid_zero_rule_answer(self):
        text = GOOD_NL.replace(
            "- Als een taak start met falende tests, dan draai je eerst de tests en lees je de foutmelding voordat je code wijzigt.",
            "Geen",
        )
        problems, _, rules = self.mod.check(text)
        self.assertEqual(problems, [])
        self.assertEqual(rules, 0)

    def test_missing_part_fails(self):
        text = GOOD.replace("## 5. How I learned", "## Notes")
        problems = self.check(text)
        self.assertTrue(any("missing part 5" in p for p in problems), problems)

    def test_empty_part_fails(self):
        text = GOOD.replace(
            "The AssertionError showed minutes against seconds. Running the test first would have surfaced it before the edit.", ""
        )
        problems = self.check(text)
        self.assertTrue(any("part 5 is empty" in p for p in problems), problems)

    def test_bullet_without_evidence_fails(self):
        text = GOOD.replace(" [evidence: parse_durations.py]", "")
        problems = self.check(text)
        self.assertTrue(any("no [evidence" in p for p in problems), problems)

    def test_unverified_is_accepted(self):
        self.assertEqual(self.check(GOOD), [])

    def test_non_bullet_in_part_2_fails(self):
        text = GOOD.replace("- Ran the failing test first", "Ran the failing test first")
        problems = self.check(text)
        self.assertTrue(any("not a bullet" in p for p in problems), problems)

    def test_four_rules_fail(self):
        text = GOOD + (
            "- If a build fails, then read the compiler error before changing code.\n"
            "- If a deploy needs a secret, then check the environment variable exists.\n"
            "- If a file is missing, then list its folder before creating it.\n"
        )
        problems = self.check(text)
        self.assertTrue(any("limit is 3" in p for p in problems), problems)

    def test_none_is_a_valid_zero_rule_answer(self):
        text = GOOD.replace(
            "- If a test fails, then run it and read the failure output before editing the code it covers.",
            "None",
        )
        problems, _, rules = self.mod.check(text)
        self.assertEqual(problems, [])
        self.assertEqual(rules, 0)

    def test_none_mixed_with_rules_fails(self):
        text = GOOD + "None\n"
        problems = self.check(text)
        self.assertTrue(problems)

    def test_rule_without_then_fails(self):
        text = GOOD.replace(
            "- If a test fails, then run it and read the failure output before editing the code it covers.",
            "- If a test fails, run it first.",
        )
        problems = self.check(text)
        self.assertTrue(any("If <situation>, then <action>" in p for p in problems), problems)

    def test_em_dash_fails(self):
        text = GOOD.replace("The cause was", "The cause \u2014 editing early \u2014 was")
        problems = self.check(text)
        self.assertTrue(any("em dash" in p for p in problems), problems)

    def test_self_score_fails(self):
        text = GOOD.replace("The user asked", "Self-score: 8/10. The user asked")
        problems = self.check(text)
        self.assertTrue(any("no score" in p for p in problems), problems)
        text = GOOD.replace(
            "- Running the test before editing showed the cause in one line.",
            "- Running the test before editing showed the cause in one line. score: 9",
        )
        self.assertTrue(self.check(text))

    def test_secret_in_report_fails(self):
        text = GOOD.replace(
            "[evidence: parse_durations.py]",
            "[evidence: parse_durations.py with token ghp_aaaaaaaaaaaaaaaaaaaa1234]",
        )
        problems = self.check(text)
        self.assertTrue(any("GitHub token" in p for p in problems), problems)

    def test_email_in_report_fails(self):
        text = GOOD.replace("the README", "the README (jan.devries@example.com)")
        problems = self.check(text)
        self.assertTrue(any("email" in p for p in problems), problems)

    def test_word_limit(self):
        text = GOOD.replace(
            "- Running the test before editing showed the cause in one line.",
            "- Running the test before editing showed the cause in one line. " + "word " * 750,
        )
        problems = self.check(text)
        self.assertTrue(any("limit is 700" in p for p in problems), problems)

    def test_parts_out_of_order_fails(self):
        parts = GOOD.split("## ")
        reordered = parts[0] + "## " + parts[2] + "## " + parts[1] + "".join("## " + p for p in parts[3:])
        problems = self.check(reordered)
        self.assertTrue(any("out of order" in p for p in problems), problems)

    def test_template_does_not_pass(self):
        folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "skills", "postmortem-this", "templates")
        for name in ("report.md", "report.nl.md"):
            code, out = self.cli(read(os.path.join(folder, name)))
            self.assertEqual(code, 1, f"{name}: {out}")


if __name__ == "__main__":
    unittest.main()
