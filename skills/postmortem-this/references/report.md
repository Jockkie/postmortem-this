# The report

One page: 700 words at most, enforced by `scripts/check_report.py`. Written in the language of the conversation, which is the language the user wrote and read in, not the language of the files or of this skill. Six parts, in this order, with the part titles of that language so the check finds them.

## Part titles per language

| # | English | Nederlands | Deutsch | Français | Español |
|---|---------|------------|---------|----------|---------|
| 1 | Goal and outcome | Doel en uitkomst | Ziel und Ergebnis | Objectif et résultat | Objetivo y resultado |
| 2 | What I did | Wat ik deed | Was ich tat | Ce que j'ai fait | Lo que hice |
| 3 | What worked | Wat werkte | Was funktioniert hat | Ce qui a marché | Lo que funcionó |
| 4 | Where it went wrong and why | Waar het misging en waarom | Wo es schiefging und warum | Ce qui a mal tourné et pourquoi | Dónde falló y por qué |
| 5 | How I learned | Hoe ik het leerde | Wie ich es lernte | Ce que j'en ai appris | Cómo lo aprendí |
| 6 | Next time | Volgende keer | Nächstes Mal | La prochaine fois | La próxima vez |

Italian and Portuguese titles are in `scripts/_lang.py` (`REPORT_HEADINGS`). For a language without a table, use its own natural titles for the six parts, its own bracket labels (`[bevis: ...]`, `[dowód: ...]`, `[overifierad]`, `[Ingen]`) and its own conditional rule form (`Om ..., ...`). The check then runs on structure: six numbered non-empty parts in order, a bracket label at the end of every part 2 bullet, and a one-line rule with a conditional opener, a comma and an action clause. It only enforces exact titles when part 1 matches a known table.

A report is checked on structure, not on English words: the six parts in order, an evidence label on every bullet in part 2, at most three rules in a conditional form (`If ..., then ...`, `Als ..., dan ...`, `Wenn ..., dann ...`, `Si ..., alors ...`, `Si ..., entonces ...`, or the opener-comma-action shape of a language without a table), and `None` or its local equivalent for zero rules.

Quotes from the user or from a transcript stay verbatim in the original language, even when the report itself is in another language. Do not translate a correction or a command output; quote it and explain it around the quote.

## 1. Goal and outcome

What the user asked, in their words, and what exists now. Include what is not done and what you are unsure of. "Mostly done" is not an outcome.

## 2. What I did

Bullets. Every bullet ends with a pointer: `[evidence: path]`, `[evidence: command and its result]`, or `[unverified]`. In another language the label may be localized (`[bewijs: ...]`, `[beleg: ...]`, `[preuve: ...]`, `[prueba: ...]`, `[bevis: ...]`, `[dowód: ...]`, `[Nachweis: ...]`) or the `[unverified]` label translated (`[onverifieerd]`, `[niet geverifieerd]`, `[non vérifié]`, `[overifierad]`, `[niepotwierdzone]`, `[unbestätigt]`). The full label list is in `scripts/_lang.py`. A claim without a pointer gets the label `[unverified]`. If the output is gone, say `[unverified]`; do not reconstruct it from memory.

## 3. What worked

What you would do again, and why it worked. One or two bullets. If nothing stands out, write "Nothing worth keeping" in the conversation language and move on.

## 4. Where it went wrong and why

Name the cause, not the symptom. The user's correction is the first source: quote it verbatim and say what in your approach it corrected. "The tests failed" is a symptom. "I rewrote the parser before reading the file, and assumed a comma separator" is a cause. If nothing went wrong, say that in one line. Do not invent a failure to fill the part.

## 5. How I learned

Which signal changed your approach (a test result, a correction, a file), and when it arrived. Then say whether it could have arrived earlier, and what would have surfaced it. One short paragraph.

## 6. Next time

At most three lines, each in the conditional form of the conversation language and nothing else:

- If <situation that recurs>, then <action another agent can take>. (English)
- Als <situatie die terugkeert>, dan <actie die een andere agent kan nemen>. (Dutch)
- Wenn <wiederkehrende Situation>, dann <Aktion, die ein anderer Agent tun kann>. (German)

The situation names a class of task, not this file or this repo. The rule has to hold outside this conversation, and outside this project: the lessons are shared across projects, so no client names, project names, file paths or confidential details. Zero lines is a valid answer: write `None` (or `Geen`, `Keine`, `Aucune`, `Ninguna`, `Ingen`, `Brak`) on its own line. Do not repeat an existing rule from the lessons file.

## Not in the report

- A score, a grade or a percentage for yourself.
- A lesson this session did not earn.
- Apologies, promises, praise of your own work, a summary of the summary.
- Secrets, tokens, email addresses, phone numbers, customer names. Name the kind of thing and where it appeared, not the value.
- Em dashes.

## Worked examples

- `evals/results/wrong-fix/report.md`: English, a session with a clear mistake and a user correction.
- `evals/results/went-well/report.md`: English, a clean session with zero rules.
- `examples/nl-report.md`: a complete Dutch report, checked with `scripts/check_report.py`.
