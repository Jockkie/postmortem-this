# Contributing

Small, plain changes are welcome. The skill stays short and the scripts stay in the standard library.

## Run the checks

```
python3 tools/build_zip.py --check
python3 tests/check_skills.py
python3 -m unittest discover -s tests -v
```

After changing anything under `skills/postmortem-this`, rebuild the zip with `python3 tools/build_zip.py` and commit `dist/postmortem-this.zip` with the change.

## Changing the report format

The six parts are what makes reports comparable across sessions and what `scripts/check_report.py` can enforce. If you change a heading, an evidence label or a limit, change the checker, the template, `references/report.md`, the tests and the README together, and add an evaluation case that would catch the old behaviour.

## Changing the lessons file

The lessons file is read by agents, so keep it readable and parseable. Any new field needs a line in `scripts/lessons.py` (`render` and `load`), a line in `references/lessons.md`, and a test that round-trips it.

## A new evaluation case

Add the case to `evals/evals.json` with the input conversation under `evals/cases/`, run the skill in a copy of the workspace, and save the report, the lessons file and the checker output under `evals/results/`. Say in `evals/results/README.md` how the run was done and what it showed, including failures. Never put a real credential or personal data in a case or a result.

## Reporting a mistake

Open an issue with the session, the report and what went wrong. Remove secrets and personal data first.
