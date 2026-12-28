#!/usr/bin/env python3
"""Check a postmortem report against the rules in references/report.md.

    python3 scripts/check_report.py report.md

The report is written in the language of the conversation. Headings, evidence labels and
rule forms are checked by structure, not by English words: the six parts must be numbered
1 to 6 in order. When the part titles match one language table from references/report.md,
all six must use that table; a language without a table is accepted when its six numbered
titles are non-empty and in order. Quotes inside the report stay in whatever language they
were spoken.

Exit 0 when the report passes. Exit 1 with a line per problem otherwise.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _guard import scan
from _lang import REPORT_HEADINGS, has_evidence_tail, is_none_line, is_rule, report_language

MAX_WORDS = 700
MAX_RULES = 3
MAX_RULE_CHARS = 300
SELF_SCORE = [
    re.compile(r"\b\d{1,3}(?:\.\d+)?\s*/\s*10\b"),
    re.compile(r"(?i)\b(?:self[- ]?score|score|grade|cijfer)\s*[:=]"),
]
PLACEHOLDER = re.compile(
    r"<(?:what|claim|situation|action|evidence|the cause|which signal|path, command"
    r"|wat\b[^>]*|bewering|pad\b[^>]*|commando[^>]*|uitvoer[^>]*|onverifieerd"
    r"|de oorzaak[^>]*|de correctie[^>]*|situatie[^>]*|actie[^>]*|welk signaal[^>]*"
    r"|niets waard[^>]*)>",
    re.I,
)
HEADING = re.compile(r"^##\s+(\d+)\.\s*(.+?)\s*$")


def parse(text):
    """Return [(number, title, body_lines)] for every numbered part heading."""
    lines = text.splitlines()
    found = []
    for i, line in enumerate(lines):
        m = HEADING.match(line)
        if m:
            found.append((i, int(m.group(1)), m.group(2)))
    sections = []
    for idx, (start, num, title) in enumerate(found):
        end = found[idx + 1][0] if idx + 1 < len(found) else len(lines)
        body = [l for l in lines[start + 1 : end]]
        sections.append((num, title, body))
    return sections


def check(text):
    problems = []

    if "\u2014" in text:
        problems.append("contains an em dash")

    words = len(text.split())
    if words > MAX_WORDS:
        problems.append(f"{words} words, limit is {MAX_WORDS}")

    for label, masked in scan(text):
        problems.append(f"looks like a {label} ({masked}); name the kind of thing and where it was, not the value")

    for pattern in SELF_SCORE:
        m = pattern.search(text)
        if m:
            problems.append(f"no score in a report (found {m.group(0)!r})")
            break

    if PLACEHOLDER.search(text):
        problems.append("still contains template placeholders; fill every part in")

    sections = parse(text)
    numbers = [num for num, _, _ in sections]
    if len(numbers) != len(set(numbers)):
        problems.append("a part heading appears more than once")
    found = {num: (title, body) for num, title, body in sections}
    for num in range(1, 7):
        if num not in found:
            problems.append(f"missing part {num}: a heading '## {num}. <title>' is required")
    if numbers != sorted(numbers):
        problems.append("parts are out of order")

    language, expected = report_language([t for n, t, _ in sorted(sections)])

    rules = 0
    for num in range(1, 7):
        if num not in found:
            continue
        title, body = found[num]
        if expected is not None:
            wanted = expected[num - 1]
            if title.strip().lower() != wanted.lower():
                problems.append(
                    f"part {num} has heading {title!r}, expected {wanted!r} for a {language} report"
                )
        content = [l.strip() for l in body if l.strip()]
        if not content:
            problems.append(f"part {num} is empty")
            continue

        if num == 2:
            for line in content:
                if not line.startswith("- "):
                    problems.append(f"part 2 item is not a bullet: {line[:60]!r}")
                elif not has_evidence_tail(line):
                    problems.append(
                        f"part 2 item has no [evidence: ...] or [unverified] label: {line[:60]!r}"
                    )

        if num == 6:
            if len(content) == 1 and is_none_line(content[0]):
                rules = 0
            else:
                for line in content:
                    if is_none_line(line):
                        problems.append("part 6 mixes None with rules")
                        continue
                    if not line.startswith("- ") or not is_rule(line[2:]):
                        problems.append(
                            f"part 6 line is not a rule of the form '- If <situation>, then <action>' "
                            f"or its equivalent in another language: {line[:60]!r}"
                        )
                        continue
                    if len(line) > MAX_RULE_CHARS:
                        problems.append(f"part 6 rule is longer than {MAX_RULE_CHARS} characters")
                rules = len(content)
                if rules > MAX_RULES:
                    problems.append(f"part 6 has {rules} rules, limit is {MAX_RULES}")

    return problems, words, rules


def detect_language(text):
    """Return the report language code when the headings match a known table, else None."""
    titles = [t for _, t, _ in sorted(parse(text))]
    return report_language(titles)[0]


def main(argv):
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if len(argv) == 2 else 2
    path = argv[1]
    if not os.path.exists(path):
        print(f"no such file: {path}")
        return 1
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"cannot read {path}: {e}")
        return 1
    problems, words, rules = check(text)
    if problems:
        print(f"{path}: {len(problems)} problem(s)")
        for p in problems:
            print(f"- {p}")
        return 1
    lang = detect_language(text) or "unknown"
    print(f"ok: 6 parts, {words} words, {rules} rule(s), language {lang}, no secrets detected")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
