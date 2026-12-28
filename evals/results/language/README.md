# language

Proof that the report and the lessons follow the language of the conversation and that the scripts check structure rather than English words.

- `transcript.txt` is the literal output of `bash evals/cases/language/demo.sh` in a throwaway HOME:
  - the full Dutch example report (`examples/nl-report.md`) passes: `ok: 6 parts, 383 words, 2 rule(s), language nl, no secrets detected`;
  - the same report with one English heading is refused with the exact part that does not match the Dutch table;
  - a Dutch rule goes into a Dutch wiki (`# Lessen` header, Dutch index line) and `lessons.py read` prints it;
  - a French report passes (`language fr`) and a French rule goes into a French wiki (`# Leçons`, `Leçons : 1 active(s)`).
- `tests/test_check_report.py` adds an unlisted-language case: a report whose part 1 heading matches no table is checked on structure only (six numbered parts in order, evidence labels, rule form, `None` in another language), plus refusal when one heading of a Dutch report is English.
- Quotes from the user stay in their original language inside the Dutch example: an English error line and an English correction are quoted verbatim.

The Dutch check output, unedited:

```
ok: 6 parts, 383 words, 2 rule(s), language nl, no secrets detected
```
