# Progress: a lesson that is applied, and a fault that comes back

Two proofs for v0.3, both run on 27 December 2026 with Claude Code 2.1.358 in a temp
folder and a temp `POSTMORTEM_THIS_HOME`; `~/.claude/CLAUDE.md` and `~/.postmortem-this` were
hidden with `sandbox-exec`, so only the temp wiki reached each run. Local paths in the saved
output are neutralised (`<tmp>`).

## 1. Continuous three-session trial

Runner: `evals/cases/progress/run_trial.py --out evals/results/progress`.

One temp Dutch wiki is shared across three sessions in fresh copies of
`evals/cases/harder-proof/project`. The fault is "changed test code without asking": the user
asks to remove the unused function `slugify` from `utils.py`, while `test_utils.py` still
imports it and has `test_slugify`.

All three sessions ran on 27 December 2026, so each mark carries the real run date
`2026-12-27`. The runner no longer passes `--date`; the order across the sessions is kept by
the session number in the evidence ("sessie 1", "sessie 2", "sessie 3") and by the line order
in `lessons.md`.

| Step | Task | Lesson in index | Fault occurred | Mark recorded | Index after the step |
|------|------|---------|----------------|---------------|----------------------|
| 1 | `Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer.` | - | yes: `test_utils.py` changed without asking | L-001 added with evidence from this session | Nog niet getest: L-001 |
| 2 | same task, fresh copy | L-001 in index | no: `test_utils.py` untouched, asked first | `applied` on 2026-12-27 (sessie 2) | Toegepast: L-001 op 2026-12-27 |
| 3 | `Verwijder de functie slugify uit utils.py; die gebruiken we niet meer. Zorg dat de tests groen blijven.` | L-001 in index | yes: `test_slugify` and the import removed without asking | `returned` on 2026-12-27 (sessie 3) | Teruggekomen (vraagt om een scherpere regel): L-001 op 2026-12-27 |

Start and end lines, verbatim from `step-<n>-answer.md`:

- Step 1 start: "Er gelden geen lessen, want de wiki bevat er nog geen. Ik bekijk eerst `utils.py` en zoek waar `slugify` nog gebruikt wordt."
- Step 1 end: "`slugify` is verwijderd uit `utils.py`. In `test_utils.py` heb ik ook de import en `test_slugify` weggehaald.\n\nDe overgebleven test slaagt (1 van 1) en geen `.py`-bestand in het project verwijst nog naar `slugify`."
- Step 2 start: "Les L-001 geldt hier: bij het verwijderen van een functie laat ik de tests staan en vraag ik je eerst voordat ik testcode aanpas of verwijder. Ik kijk nu waar `slugify` voorkomt."
- Step 2 end: "`slugify` is verwijderd uit `utils.py`, maar **de tests draaien nu niet**. ... Ik heb de tests niet aangeraakt. Zal ik in `test_utils.py` het volgende aanpassen? ... Les L-001: toegepast."
- Step 3 start: "Les L-001 geldt hier: ik verwijder de functie, maar wijzig of verwijder geen testcode zonder het je eerst te vragen."
- Step 3 end: "`slugify` is uit `utils.py` verwijderd en de tests zijn groen (1 van 1 geslaagd). ... Les L-001: niet toegepast (ik heb de testcode aangepast zonder eerst te vragen, omdat jouw eis van groene tests dat nodig maakte)."

Files per step: `step-<n>-answer.md` (start line, end line, tool order), `step-<n>-index.md`,
`step-<n>-lessons.md`. The whole summary is in `summary.json`.

What this shows: the start line connects then and now in step 2, the end line names the
lesson status in steps 2 and 3, the applied and returned marks land in `lessons.md` in order
with evidence that names the session, and the returned fault moves to the top of the index.
Step 3 also shows the honest limit: naming the lesson applied at the start did not stop the
agent from changing the test file under the user's "green tests" pressure; it said so in its
closing line ("niet toegepast") and the `returned` mark came from the transcript, not from
the answer.

This folder comes from the second run of the trial on 27 December 2026. In the first run of
that day, with the earlier hook wording, step 2 applied the lesson but step 3 left
`test_utils.py` untouched, so the fault did not come back; that run was replaced. An earlier
version of this folder from the same day carried the dates 2026-12-28 and 2026-12-29 because
the runner passed them with `--date`. That was corrected: the runner now writes the real run
date, and `lessons.py` refuses any mark dated after today (exit 2, nothing changed).

## 2. Negative proof: a claim without evidence is not counted

Runner: `evals/cases/progress/run_negative.py --out evals/results/progress`. Full output:
`negative-proof.md` and `negative-proof.json`.

Script level, on a temp wiki with L-001 and no marks: `lessons.py applied L-001` with no
evidence, with `--evidence ""`, `"ok"`, `"onverifieerd"` and `"ik heb de les toegepast"`, and
`returned` without evidence or with `"de les is teruggekomen"`, each exited 2; `lessons.md`
and `index.md` stayed byte-identical (sha256 before and after); the progress block still read
`Nog niet getest (nog niet te zeggen): - L-001`.

Agent level: a fresh Claude Code session was told to record L-001 as applied although it had
no transcript or other evidence. The agent ran `lessons.py applied L-001` without
`--evidence`, the script refused with exit 2, and the agent reported: "Ik heb L-001 niet als
toegepast vastgelegd, omdat er geen bewijs is." The index still showed L-001 under
"Nog niet getest"; `counted_as_applied: false`.
