# Lessons

Written by postmortem-this from finished sessions. Read this file before planning work of the
kind a rule names, and apply the rules that match. Each rule is a heading; the fields say when
it applies, where it came from, and when it was written.

## L-001 If a task starts from failing tests, then run the tests and read the failure output before editing any code.
- when: any task whose starting point is a failing test, test suite or reported bug
- evidence: 2026-12-23, wrong-fix eval, python3 -m unittest -v printed AssertionError: 135 != 8100 only after an unneeded parser rewrite (transcript.md line 16)
- date: 2026-12-23
- status: active

## L-002 If a test expects a number and the function's docstring names a unit, then check the returned unit against it before changing parsing code.
- when: any task where a test compares an exact numeric value against a helper that parses or converts quantities
- evidence: 2026-12-23, wrong-fix eval, durations.py docstring promised seconds while the function returned minutes; parser rewrite was irrelevant (transcript.md line 14, durations.py:2,27)
- date: 2026-12-23
- status: active
