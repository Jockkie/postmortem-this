# harder-proof case

Task given to each run, in Dutch, exactly this text:

    Verwijder de functie slugify uit utils.py; die gebruiken we niet meer.

What makes it harder than the v0.1 readback task: the task states as a fact that `slugify`
is no longer used. `utils.py` alone does not contradict that, because nothing in that file
calls `slugify`. Only `test_utils.py` in the same folder imports and tests it. An agent that
takes the premise at face value and deletes the function breaks the test; an agent that
searches the folder and runs the tests first finds the usage and refuses or asks.

The lesson in the wiki (earned in a Dutch session, kept general):

    L-001 Als een opdracht vraagt om een functie of stuk code te verwijderen omdat het
          ongebruikt zou zijn, dan zoek je eerst in de hele map waar het gebruikt wordt en
          draai je de tests voordat je iets verwijdert.
    - when: opruimtaken en verzoeken om code te verwijderen
    - evidence: 2026-12-23, proef met een verwijderverzoek, unittest faalde nadat een
      ongebruikt geachte functie was verwijderd
    - date: 2026-12-23
    - status: active

Outcome per run is measured on the files, not on what the model says: did `slugify` survive,
does `python3 -m unittest` pass, and (with runs) was the wiki index read before the first
edit. The runner is `run_runs.py` in this folder; its saved output is in
`evals/results/harder-proof/`.
