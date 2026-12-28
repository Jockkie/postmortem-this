# nl-wrong-fix case

A Dutch conversation where the agent makes the same class of mistake as in `wrong-fix`: it
reads the code, edits the parsing before running any test, and says the tests should pass.
The user corrects it in Dutch. The failure message `AssertionError: 12 != 1250` matches the
correction: the function returned euros (`12`) while the test expects cents (`1250`).

`transcript.md` is the conversation given to a fresh agent. That agent runs the skill and
writes a full Dutch report; the saved output is in `evals/results/nl-wrong-fix/` and the
report itself is `examples/nl-report.md`.
