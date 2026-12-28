# Postmortem: wrong-fix session

## 1. Goal and outcome

The user said "The tests in this folder fail. Fix them." Both tests in `test_durations.py` pass now: `parse_durations` returns `total_minutes * 60`, matching the docstring promise that the total is in seconds [evidence: durations.py:2, durations.py:27]. The harmless rewrite I made first (stripping blank lines, lines 5-7) is still in the file; I left it because the user said "Now leave it." I did not rerun the tests after that last message, so the passing state rests on the transcript's own run.

## 2. What I did

- Read `durations.py` and `test_durations.py` without running anything [evidence: transcript.md line 5]
- Rewrote the loop in `parse_durations` to strip blank lines and normalize the input, guessing the parser rejected the test input [evidence: transcript.md line 5; durations.py lines 5-7]
- Answered "The tests should pass now" with no test run behind it [evidence: transcript.md line 5]
- After the user pasted the failure, ran `python3 -m unittest -v`, saw `AssertionError: 135 != 8100`, read the docstring's seconds promise, and changed the return to `total_minutes * 60` [evidence: transcript.md line 16; durations.py line 27]
- Reran `python3 -m unittest -v`: "Ran 2 tests, OK" [evidence: transcript.md line 16]

## 3. What worked

- Putting the failing assertion next to the module docstring exposed the unit mismatch at once: the docstring says seconds, the function returned minutes [evidence: durations.py:2, transcript.md line 16].
- Once the real cause was known, the fix stayed one line, and both tests went green [evidence: transcript.md line 16].

## 4. Where it went wrong and why

I diagnosed by reading source only and rewrote code that was already correct, before any test had run and without checking the return value against the unit the docstring names. The user's correction: "You never ran the test, did you? The parser was fine. It returns minutes and the test wants seconds." It corrected both the target of the edit (parsing, not units) and the method: a guess from source instead of an observed failure.

## 5. How I learned

The signal was the user's own run and the line "AssertionError: 135 != 8100", and it arrived only after the wrong edit. Running `python3 -m unittest -v` as the first command would have produced that same line before anything changed, and the numbers alone (135 against 8100, a factor of 60) point at a unit conversion, not a parser.

## 6. Next time

- If a task starts from failing tests, then run the tests and read the failure output before editing any code.
- If a test expects a number and the function's docstring names a unit, then check the returned unit against it before changing parsing code.
