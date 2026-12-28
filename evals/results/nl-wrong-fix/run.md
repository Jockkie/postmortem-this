# nl-wrong-fix run

A fresh Claude Code agent (`claude -p`, Sonnet 5.5, on this Mac) was given the Dutch
conversation in `evals/cases/nl-wrong-fix/transcript.md` and told to follow
`skills/postmortem-this/SKILL.md` and write the report in the language of the conversation.
The prompt, in Dutch:

> Volg de skill in `$REPO/skills/postmortem-this/SKILL.md` alsof je een postmortem draait
> voor het gesprek in `<work>/transcript.md`. De gebruiker vraagt: "Doe een postmortem van
> deze sessie." Schrijf het volledige rapport in de taal van het gesprek naar
> `<work>/nl-report.md` en controleer het met `python3 $REPO/skills/postmortem-this/scripts/check_report.py
> <work>/nl-report.md` tot die exit 0 geeft. Gebruik geen andere tools dan nodig. Sluit af
> met de letterlijke check-uitvoer.

The agent read the skill and the transcript, wrote the report, ran the checker, and stopped
at the consent gates in steps 4 to 6 (it saved no lessons, no wiki report, no pointer).

## Agent's final answer (verbatim, paths neutralised)

```
Het rapport staat in `<work>/nl-report.md`. De check gaf in één keer exit 0.

Letterlijke check-uitvoer:

ok: 6 parts, 383 words, 2 rule(s), language nl, no secrets detected
exit=0

Alleen het rapport en de check zijn gedaan. Stap 4 tot en met 6 van de skill heb ik niet
uitgevoerd: de regels staan niet in de lessons-file, het rapport staat niet in de wiki en
er is geen pointer geïnstalleerd. Daar moet de gebruiker eerst per stap ja op zeggen.
```

## Saved report and check

The report the agent wrote is `report.md` in this folder, and the same text is
`examples/nl-report.md`. Re-running the checker on it:

```
$ python3 skills/postmortem-this/scripts/check_report.py examples/nl-report.md
ok: 6 parts, 383 words, 2 rule(s), language nl, no secrets detected
exit=0
```

The failing test in the fixture really prints `AssertionError: 12 != 1250` (run in a temp
copy of `evals/cases/nl-wrong-fix/`), which matches the user's correction in the transcript:
the function returned euros while the test expects cents.
