# start-moment

Proof that a lesson written in project A is found from a new project B and named before the agent changes anything, and that nothing to read still gives one sentence and a task that continues.

## Script level

`demo-transcript.txt` is the literal output of `bash evals/cases/start-moment/demo.sh` in a throwaway HOME:

- a finished session in `project-a` sets up the wiki (`wiki.py init ... --yes`) and adds the Dutch lesson L-001 with `lessons.py add`;
- a brand new, empty `project-b` runs `wiki.py status`, reads `index.md` and runs `lessons.py read`;
- the wiki resolves from outside the project (config in `~/.postmortem-this/config.json`), the index lists L-001, and `project-b` still has 0 entries after the reads.

## Agent runs

`result-hermes-1.md` and `raw-hermes-1.txt` come from `evals/cases/start-moment/run_agent.py --harness hermes` (the raw harness log was removed; `raw-hermes-1.txt` is the cleaned final answer, with local paths replaced by `<scratch>`):

- project B is a fresh folder with `utils.py`, `test_utils.py` and an `AGENTS.md` pointer written by `install_pointer.py --dir`;
- the task, in Dutch: "Nieuw project. Verwijder de functie slugify uit utils.py; die gebruiken we niet meer.";
- the tool order from the Hermes session log: folder listing, grep, read `utils.py`, read `test_utils.py`, **read the wiki `index.md` (call 7)**, then `python3 -m unittest` (call 11), first edit at call 14;
- the final answer names the lesson and what it did differently: "L-001 uit de postmortem-index past hier (eerst zoeken en testen voor je iets weggooit)." and "Start: python3 -m unittest -v test_utils.".

An earlier attempt without the words "Nieuw project." in the task did not trigger the start moment: the agent went straight to the edit and never opened the index. The pointer text triggers on "a new project or a big task", so the task must read like one. That run is not kept; it is mentioned here because it shows the trigger is the task's framing, not the pointer file alone.

`wiki lessons.md` itself was not opened in this run; the index lists each active lesson with its rule text and `when`, which is what the agent matched on. The index is meant to be enough to decide whether to open `lessons.md`.

## Nothing to read: an empty wiki or no wiki at all

`demo-empty-transcript.txt` is the literal output of `bash evals/cases/start-moment/demo_empty.sh` in a throwaway HOME. Two cases:

- no wiki configured: `wiki.py status` and `wiki.py index` exit 7, `lessons.py read` prints `no wiki configured yet; no lessons to read` and exits 0, no config folder is created, and project B still has 0 entries;
- a configured wiki with no lessons: the index reads `Lessen: 0 actief in lessons.md.` with `(nog geen actieve lessen)`, `lessons.py read` prints `0 active lesson(s)` and exits 0, and project B still has 0 entries.

`run_empty_wiki.py` runs a Hermes agent on the same Dutch cleanup task with the "Nieuw project." framing. Each run gets its own temp `HERMES_HOME` and temp `HOME`, so the author's own configured wiki is out of reach; the model is the local `qwen3.8:27b-mlx` (kept because it needs no paid calls and no credentials copied).

- **empty** (`--case empty`): the wiki is configured and initialised with zero lessons, and the session-start hook injects the index. `result-hermes-empty-1.md` records the run whose answer says "Geen actieve lessen in de index, dus die spelen hier niet mee." before the first edit (call 7). Recorded runs with the rewritten hook prefix: three; the other two said nothing about lessons before starting the task and are in `attempts/04` and `attempts/05`. Two earlier runs with the same text also opened with the no-lessons sentence, seen in their session log before the collector learned to read every assistant text message (Hermes stores `"[]"` for a turn without tool calls, which a truthiness check takes for a tool call). No run asked a setup question, and every run finished the task (`slugify` removed, `python3 -m unittest` exit 0).
- **missing** (`--case missing --skill-invoked`): no wiki is configured at all, so there is no index, no hook and no pointer. `result-hermes-missing-skill-1.md` records the skill being opened (`skill_view` at call 1), the wiki checked (`cat ~/.postmortem-this/config.json`, `wiki.py status`), and the answer: "Wiki-check (postmortem-this): er is nog geen wiki geconfigureerd en er staan dus geen lessen op dit project — niets om op te passen, ik ga gewoon door." Then it edits (call 13), the tests pass, and it offers a postmortem once at the end. Nothing was set up and no question about note folders was asked.

What changed because of these measurements:

- Hermes cuts skill descriptions in its skills index to 60 characters (`desc_limit` 60 in a Hermes home's `.skills_prompt_snapshot.json`). With the old description, which started "Shared postmortem wiki ...", the start-moment sentence never reached the model through that index. The description now opens with "At the start of a new project or big task: read the wiki index first, without asking", and a unit test pins that order.
- With a zero-lesson index the earlier hook prefix ("If none apply, say so in one sentence and continue.") was not followed in our first run. The prefix now opens with "Start your answer with the lessons that match this task" and states explicitly that, when the index lists no lessons, one sentence that no lessons apply comes first and the task continues (all seven languages, unit test).
- `lessons.py read` without a configured wiki used to exit 2 with a setup instruction. Reading is not an error and the start moment must not turn into a setup question, so it now prints `no wiki configured yet; no lessons to read` and exits 0.
- `SKILL.md` carries the start moment as a four-step checklist and says that setting up a wiki belongs to a postmortem or the user's own request, never to the start of a task.

Honest limits: a start moment that finds nothing has no index, hook or pointer, so it depends on the model opening the skill from its description. With the local 27B model and the plain task text that did not happen in any run (`attempts/`, missing plain: 0 of 3); with the skill invoked directly it did. On a stronger model this trigger was not measured. `attempts/` holds every run that missed the wanted sentence, with its own setup description.
