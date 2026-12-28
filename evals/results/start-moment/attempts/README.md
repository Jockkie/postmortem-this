# Attempts that missed

These runs did not show the wanted behaviour. They are kept as they are; each file names its own setup, task and measured outcome. Between them the skill text and the runner changed, and the README next to this folder carries the counts and what changed because of them.

- `00-missing-plain-original-description.md`: no wiki configured, plain task framing, the description still started with "Shared postmortem wiki ...". The agent went straight to the task and never looked for a wiki.
- `01-missing-plain-description-with-config-path.md`: same case, with the wiki path added to the description. Same outcome.
- `02-empty-plain-before-hook-prefix-rewrite.md`: empty wiki, index injected, the hook prefix still said "If none apply, say so in one sentence and continue." The agent did the task without the sentence.
- `03-missing-plain-description-start-moment-first.md`: the description now starts with the start moment (Hermes cuts it to 60 characters in its skills index). The local model still did not open the skill: 44 skills are listed and a 27B model ignored the list.
- `04-empty-plain-no-sentence-recorded.md`: hook prefix rewritten to ask for the sentence in the first answer. This run did not say it, while other runs with the same text did (see the README), so with this model the sentence appears in some runs and not others.
- `05-empty-plain-no-sentence-run6.md`: same case and text, second recorded run without the sentence; the next run with the same text said it (see `result-hermes-empty-1.md`).

None of these files are a failure of the skill text to state the branch: `demo-empty-transcript.txt` and the unit tests pin the text and the script output. They show how far a weak local model follows an instruction that only lives in a description or an injected prefix.
