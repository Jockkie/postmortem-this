#!/usr/bin/env python3
"""Manage the shared lessons file that postmortem-this writes and later runs read.

    python3 scripts/lessons.py read
    python3 scripts/lessons.py add --rule "If X, then Y" --when "..." --evidence "..."
    python3 scripts/lessons.py confirm L-001 --evidence "..." [--date YYYY-MM-DD]
    python3 scripts/lessons.py applied L-001 --evidence "..." [--date YYYY-MM-DD]
    python3 scripts/lessons.py returned L-001 --evidence "..." [--date YYYY-MM-DD]
    python3 scripts/lessons.py merge --from L-004 --into L-002 [--rule "..."] [--evidence "..."]
    python3 scripts/lessons.py retire L-004 --reason "..."
    python3 scripts/lessons.py list

The path comes from ~/.postmortem-this/config.json (the shared wiki), override with
--lessons PATH or POSTMORTEM_THIS_LESSONS. Rule text may be in any supported language; the
field names are fixed keys. Writes take an exclusive lock and replace the file atomically, so
two agents adding at the same time keep both lessons. An unreadable file is reported and left
untouched.

`confirm` marks an existing active lesson as met again (the same rule found in another
session): it updates the date and appends `- confirmed: YYYY-MM-DD, <evidence>` instead of
adding a second copy.

The cap never loses a lesson. When lessons.md would pass its byte cap, the oldest retired
lessons move to lessons-archive.md in the same wiki folder, so they stay searchable. A new
lesson gets the next number above lessons.md and lessons-archive.md together, under the same
lock, so a number is never used twice. The index names the archive and how many retired
lessons it holds.

`applied` and `returned` record what happened to a lesson later. Both need evidence: a
pointer to a transcript line, command output or file. Without evidence nothing is recorded
and the lesson is not counted as applied or returned. A mark dated after today is refused:
the task that earned it cannot have happened yet. The later of the local date and the UTC
date counts as today, so a writer whose clock is a day ahead around midnight is not refused.

Exit codes: 0 ok, 2 bad input, 3 secret or personal data refused, 4 duplicate, 5 cap reached,
6 looks like a copied instruction, 7 unreadable or read-only file, or unconfigured wiki,
8 looks like a client or project name.
"""

import argparse
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _guard import private_names, scan, scan_injection, scan_names
from _lang import ARCHIVE_HEADER, LESSON_HEADER, is_rule, normalize_lang
from _store import (
    ARCHIVE_NAME,
    UnreadableFile,
    atomic_write,
    ensure_writable,
    file_lock,
    load_config,
    prepare_index,
    read_text,
    wiki_language,
)

MAX_ACTIVE = 25
MAX_BYTES = 12000
MAX_RULE = 240
MAX_WHEN = 200
MAX_EVIDENCE = 400
DUP_THRESHOLD = 0.55
MIN_EVENT_EVIDENCE = 12
EVENT_KEYS = ("applied", "returned")
CONFIRM_KEY = "confirmed"
# Words that claim an outcome without pointing at anything. Not counted as evidence.
PLACEHOLDER_EVIDENCE = {
    "onverifieerd", "unverified", "onbevestigd", "niet geverifieerd", "geen idee",
    "ik denk het", "n.v.t", "n.v.t.", "nvt", "n/a", "geen", "none", "niets", "nothing",
    "ja", "yes", "ok", "klaar", "done", "gedaan", "true", "waar", "waar gebeurd",
    "bewijs", "evidence", "proof", "test", "geen bewijs", "no evidence",
}
# A mark needs a pointer to where it showed: a line, file, command, output, test or session.
EVIDENCE_POINTER = re.compile(
    r"\d|[:/\\]|\.\w{2,4}\b|transcript|bestand|\bfile\b|output|uitvoer|commando|"
    r"\bcommand\b|commit|\btest|sessie|session",
    re.I,
)

STOPWORDS = {
    # English
    "the", "and", "for", "that", "with", "you", "your", "any", "all", "then", "than",
    "when", "from", "into", "not", "this", "have", "has", "are", "was", "were", "will",
    "can", "but", "before", "after", "its", "it's", "one", "only", "use", "using",
    # Dutch
    "het", "een", "van", "dat", "die", "met", "voor", "niet", "maar", "als", "dan",
    "wanneer", "voordat", "nadat", "naar", "ook", "zijn", "wordt", "worden", "heeft",
    "hebben", "deze", "dit", "wat", "waar", "hoe", "je", "jouw",
    # German
    "der", "das", "und", "mit", "für", "nicht", "wenn", "dann", "bevor", "nachdem",
    "eine", "einen", "einem", "ist", "sind", "wird", "werden", "dass", "auf", "vor",
    # French
    "les", "des", "une", "pour", "avec", "dans", "pas", "que", "qui", "avant", "apres",
    "après", "quand", "alors", "est", "sont", "sur", "par", "ne", "se",
    # Spanish / Italian / Portuguese
    "los", "las", "una", "para", "con", "por", "cuando", "antes", "despues",
    "después", "entonces", "son", "esta", "este", "del", "nel", "allora", "prima",
    "depois", "então", "uma", "não",
}

ID_LINE = re.compile(r"^##\s+(L-\d{3})\s+(.+?)\s*$")
# Letters in any script plus underscore, so a localized key with an umlaut or accent
# ("zurückgekommen", "toegevoegd") is read instead of being refused as an unknown line.
FIELD_LINE = re.compile(r"^-\s+([^\W\d]+):\s*(.*?)\s*$")
DATE_FORM = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def latest_accepted_date(local_today=None, utc_today=None):
    """The latest date an outcome mark may carry.

    Normally the local date. Around midnight a writer on a UTC clock, or in another
    timezone, can be a day ahead or behind the machine that reads the file, so the later
    of local today and UTC today is accepted: a date the writer's own clock calls today is
    never refused, and a date after both is in the future.
    """
    if local_today is None:
        local_today = datetime.date.today()
    if utc_today is None:
        utc_today = datetime.datetime.now(datetime.timezone.utc).date()
    return max(local_today, utc_today)

FIELD_ALIASES = {
    "wanneer": "when",
    "wann": "when",
    "quand": "when",
    "cuando": "when",
    "bewijs": "evidence",
    "beleg": "evidence",
    "preuve": "evidence",
    "prueba": "evidence",
    "datum": "date",
    "gepensioneerd": "retired",
    "toegepast": "applied",
    "teruggekomen": "returned",
    "angewandt": "applied",
    "angewendet": "applied",
    "zurückgekommen": "returned",
    "zurueckgekommen": "returned",
}


class Lesson:
    def __init__(self, id, rule, when, evidence, date, status="active", retired="", flag="",
                 events=None, confirmed=None):
        self.id = id
        self.rule = rule
        self.when = when
        self.evidence = evidence
        self.date = date
        self.status = status
        self.retired = retired
        self.flag = flag
        # (kind, date, text) in the order they were recorded: "applied" or "returned".
        self.events = list(events or [])
        # (date, text) per confirm: the same rule met again in another session.
        self.confirmed = list(confirmed or [])

    def render(self):
        lines = [
            f"## {self.id} {self.rule}",
            f"- when: {self.when}",
            f"- evidence: {self.evidence}",
            f"- date: {self.date}",
            f"- status: {self.status}",
        ]
        for kind, date, text in self.events:
            lines.append(f"- {kind}: {date}, {text}")
        for date, text in self.confirmed:
            lines.append(f"- {CONFIRM_KEY}: {date}, {text}")
        if self.retired:
            lines.append(f"- retired: {self.retired}")
        if self.flag:
            lines.append(f"- flag: {self.flag}")
        return "\n".join(lines)


def default_path(explicit=None):
    if explicit:
        return explicit
    env = os.environ.get("POSTMORTEM_THIS_LESSONS")
    if env:
        return env
    config = load_config()
    if config and config.get("wiki"):
        return os.path.join(config["wiki"], "lessons.md")
    return None


def header_language(text):
    if not text:
        return "en"
    lines = [l.strip().lower() for l in text.splitlines() if l.strip()]
    first = lines[0] if lines else ""
    for prefix, code in [
        ("# lessen", "nl"),
        ("# lehren", "de"),
        ("# leçons", "fr"),
        ("# lecciones", "es"),
        ("# lezioni", "it"),
        ("# lições", "pt"),
    ]:
        if first.startswith(prefix):
            return code
    return "en"


def load(path):
    """Read the lessons file. Returns a list of Lesson. Raises ValueError or UnreadableFile."""
    text = read_text(path)
    if text is None:
        return []
    lines = text.splitlines()
    blocks = []
    current = None
    stray = []
    for line in lines:
        m = ID_LINE.match(line)
        if m:
            if current is not None:
                blocks.append(current)
            current = {"id": m.group(1), "rule": m.group(2), "fields": {}, "events": [],
                       "confirmed": []}
            continue
        if current is not None:
            fm = FIELD_LINE.match(line)
            if fm:
                key = fm.group(1).lower()
                key = FIELD_ALIASES.get(key, key)
                if key in EVENT_KEYS or key == CONFIRM_KEY:
                    date, _, text = fm.group(2).partition(", ")
                    date, text = date.strip(), text.strip()
                    if not DATE_FORM.match(date) or not text:
                        raise ValueError(
                            f"{current['id']}: '{key}' needs a date and evidence, written as "
                            "'YYYY-MM-DD, where the proof is'"
                        )
                    if key == CONFIRM_KEY:
                        current["confirmed"].append((date, text))
                    else:
                        current["events"].append((key, date, text))
                else:
                    current["fields"][key] = fm.group(2)
            elif line.strip():
                raise ValueError(f"unrecognized line under {current['id']}: {line!r}")
        else:
            if line.strip() and not line.startswith("#"):
                stray.append(line.strip())
    if current is not None:
        blocks.append(current)
    if stray and not blocks:
        first = next((l for l in lines if l.strip()), "")
        if not first.startswith("#"):
            raise ValueError(
                f"{path} has text that is not a lessons file; move it or start from an empty file"
            )
    lessons = []
    for b in blocks:
        f = b["fields"]
        lessons.append(
            Lesson(
                id=b["id"],
                rule=b["rule"],
                when=f.get("when", ""),
                evidence=f.get("evidence", ""),
                date=f.get("date", ""),
                status=f.get("status", "active") or "active",
                retired=f.get("retired", ""),
                flag=f.get("flag", ""),
                events=b["events"],
                confirmed=b.get("confirmed", []),
            )
        )
    return lessons


def dump(lessons, lang="en"):
    active = [l for l in lessons if l.status == "active"]
    retired = [l for l in lessons if l.status != "active"]
    ordered = sorted(active, key=lambda l: l.id) + sorted(retired, key=lambda l: l.id)
    body = "\n\n".join(l.render() for l in ordered)
    header = LESSON_HEADER[normalize_lang(lang)]
    return header + (body + "\n" if body else "")


def save(path, lessons, lang=None):
    if lang is None:
        lang = header_language(read_text(path))
    atomic_write(path, dump(lessons, lang))


def language_for_path(path):
    """Pick the wiki language when the path sits in the configured wiki, else keep the file's."""
    wiki_dir = os.path.dirname(os.path.abspath(path))
    try:
        config = load_config()
    except UnreadableFile:
        config = None
    if config and os.path.abspath(config.get("wiki", "")) == wiki_dir:
        return wiki_language(config)
    try:
        return header_language(read_text(path))
    except UnreadableFile:
        pass
    if config:
        return wiki_language(config)
    return "en"


def index_update(path, lessons):
    """Return (index_path, new_text) for the index next to the lessons file, or (None, None)."""
    wiki_dir = os.path.dirname(os.path.abspath(path))
    index_path = os.path.join(wiki_dir, "index.md")
    new = prepare_index(wiki_dir, lessons, language_for_path(path))
    if new is None:
        return None, None
    return index_path, new


def tokens(text):
    words = re.findall(r"[^\W_]+", text.lower(), re.UNICODE)
    return {w for w in words if len(w) >= 3 and w not in STOPWORDS}


def similarity(a, b):
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def clean(text):
    return " ".join(text.split())


def refuse_secrets(fields):
    for name, value in fields.items():
        hits = scan(value)
        if hits:
            label, masked = hits[0]
            print(
                f"refused: {name} contains what looks like a {label} ({masked}). "
                "Name the kind of thing and where it appeared, not the value."
            )
            return 3
    for name, value in fields.items():
        injected = scan_injection(value)
        if injected:
            print(
                f"refused: {name} contains a phrase that reads like an instruction copied from "
                f"the conversation ({injected[0]!r}). Write the lesson as a rule about your own "
                "process."
            )
            return 6
    return refuse_private_names(fields)


def refuse_private_names(fields):
    """Hold back a lesson that carries a client or project name; it would travel everywhere."""
    names = private_names()
    for name, value in fields.items():
        hits = scan_names(value, names)
        if hits:
            label, masked = hits[0]
            print(
                f"refused: {name} mentions what looks like a {label} ({masked}). Lessons are "
                "shared across every project on this computer: state the class of task and the "
                "behaviour, without the client, project or repo name."
            )
            return 8
    return 0


def name_flag(*texts):
    """Return the flag text when any text trips the name screen, otherwise ''."""
    names = private_names()
    for text in texts:
        if text and scan_names(text, names):
            return "mentions a client or project name; rewrite it for any project before sharing"
    return ""


def validate_rule(rule):
    if len(rule) > MAX_RULE:
        return f"rule is {len(rule)} characters, limit is {MAX_RULE}"
    if not is_rule(rule):
        return (
            "a rule must read 'If <situation>, then <action>' on one line, or the same form in "
            "the language of the conversation ('Als <situatie>, dan <actie>', 'Wenn ..., dann "
            "...', 'Si ..., alors ...')"
        )
    return None


def find_duplicate(lessons, rule):
    """Return (lesson, similarity) for the closest active lesson at or above the threshold."""
    best, best_sim = None, 0.0
    for l in active(lessons):
        sim = similarity(rule, l.rule)
        if sim > best_sim:
            best, best_sim = l, sim
    if best is not None and best_sim >= DUP_THRESHOLD:
        return best, best_sim
    return None, best_sim


def next_id(lessons, reserved=()):
    """Next free id, above the highest number in lessons.md and in the archive together."""
    numbers = [int(l.id.split("-")[1]) for l in lessons]
    numbers += [int(i.split("-")[1]) for i in reserved]
    return f"L-{(max(numbers) + 1 if numbers else 1):03d}"


def archive_path(lessons_path):
    """The archive lives next to lessons.md, in the same wiki folder."""
    return os.path.join(os.path.dirname(os.path.abspath(lessons_path)), ARCHIVE_NAME)


def archive_ids(lessons_path):
    """Ids already used in lessons-archive.md, so a number is never handed out twice."""
    text = read_text(archive_path(lessons_path))
    if not text:
        return set()
    return set(re.findall(r"^##\s+(L-\d{3})\b", text, re.M))


def active(lessons):
    return [l for l in lessons if l.status == "active"]


def oldest(lessons, n=5):
    return sorted(active(lessons), key=lambda l: (l.date, l.id))[:n]


def fit(lessons, lang="en"):
    """Move the oldest retired lessons out until the file fits. Returns (kept, moved_out)."""
    kept, dropped = list(lessons), []
    while len(dump(kept, lang).encode("utf-8")) > MAX_BYTES:
        retired = sorted((l for l in kept if l.status != "active"), key=lambda l: (l.retired, l.id))
        if not retired:
            break
        kept.remove(retired[0])
        dropped.append(retired[0])
    return kept, dropped


def report_dropped(dropped, path=None):
    target = archive_path(path) if path else ARCHIVE_NAME
    for l in dropped:
        print(f"moved retired {l.id} to {target} to stay under {MAX_BYTES} bytes: {l.rule}")


def append_archive(lessons_path, moved, lang="en"):
    """Append lessons that leave lessons.md to lessons-archive.md. Never deletes a lesson.

    Raises UnreadableFile when the archive exists but cannot be read, so the caller can abort
    before lessons.md changes. A lesson whose id is already in the archive and whose block is
    identical is skipped; a different block with that id is added next to it and reported, so
    nothing is lost even when an older version reused a number.
    """
    if not moved:
        return []
    target = archive_path(lessons_path)
    existing = read_text(target) or ""
    if not existing.strip():
        code = normalize_lang(lang)
        existing = ARCHIVE_HEADER.get(code, ARCHIVE_HEADER["en"])
    seen = set(re.findall(r"^##\s+(L-\d{3})\b", existing, re.M))
    blocks = []
    for l in moved:
        block = l.render()
        if l.id in seen:
            if block in existing:
                continue
            print(
                f"note: {target} already holds {l.id}; added the copy from lessons.md next to "
                "it so nothing is lost"
            )
        blocks.append(block)
        seen.add(l.id)
    if blocks:
        body = existing.rstrip("\n") + "\n\n" + "\n\n".join(blocks) + "\n"
        atomic_write(target, body)
    return [l.id for l in moved]


def restore_archive(archive_file, previous):
    """Put lessons-archive.md back after a failed write, so no half-finished move remains."""
    if previous is None:
        if os.path.exists(archive_file):
            os.unlink(archive_file)
    else:
        atomic_write(archive_file, previous)


def persist(path, lessons, archive_extra=None):
    """Fit under the byte cap, archive what moves out, save lessons.md and update the index.

    A retired lesson that no longer fits moves to lessons-archive.md before lessons.md drops
    it, so the cap never loses a lesson. Returns (saved, moved_out); saved is None when the
    file still passes MAX_BYTES and nothing was changed.
    """
    lang = language_for_path(path)
    projected, dropped = fit(lessons, lang)
    body = dump(projected, lang)
    if len(body.encode("utf-8")) > MAX_BYTES:
        print(
            f"error: the file would be {len(body.encode('utf-8'))} bytes, cap is "
            f"{MAX_BYTES}; nothing was changed"
        )
        return None, None
    moved = list(archive_extra or []) + dropped
    archive_file = archive_path(path)
    previous = read_text(archive_file) if moved else None
    archive_written = False
    saved = False
    try:
        if moved:
            append_archive(path, moved, lang)
            archive_written = True
        index_path, index_text = index_update(path, projected)
        save(path, projected, lang)
        saved = True
        if index_path and index_text is not None:
            atomic_write(index_path, index_text)
    except BaseException:
        if archive_written and not saved:
            restore_archive(archive_file, previous)
        raise
    report_dropped(dropped, path)
    return projected, dropped


def room_help(lessons):
    """Say how to make room without losing a lesson, then list the oldest active ones."""
    print("Nothing is lost when you make room:")
    print('  - retire the weakest lesson: lessons.py retire <id> --reason "..."')
    print(f"    it moves to {ARCHIVE_NAME}, keeps its number and stays searchable")
    print('  - fold two near-identical lessons: lessons.py merge --from L-00x --into L-00y '
          '--rule "..." --evidence "..."')
    print('  - if the rule already exists: lessons.py confirm <id> --evidence "..."')
    print(f"  - lesson numbers are never reused: a new lesson is numbered above lessons.md and "
          f"{ARCHIVE_NAME} together")
    print("Oldest active first:")
    for l in oldest(lessons):
        print(f"  {l.id} {l.date} {l.rule}")


def _resolve_path(args):
    try:
        path = default_path(args.lessons)
    except UnreadableFile as e:
        print(f"error: {e}")
        return None
    if not path:
        print(
            "error: no shared wiki configured. Ask the user where their notes live, then run "
            "`python3 scripts/wiki.py init --path <folder> --language <lang>` with --yes after "
            "they agree, or pass --lessons PATH."
        )
        return None
    return path


def cmd_read(args):
    # Reading is never an error when no wiki exists yet: a new project starts without one.
    # Setting up a wiki belongs to a postmortem or the user's own request, not to a read.
    try:
        path = default_path(args.lessons)
    except UnreadableFile as e:
        print(f"error: {e}")
        return 7
    if not path:
        print("no wiki configured yet; no lessons to read")
        return 0
    try:
        lessons = load(path)
    except (ValueError, UnreadableFile) as e:
        print(f"error: {e}")
        return 7 if isinstance(e, UnreadableFile) else 2
    current = active(lessons)
    if not os.path.exists(path):
        print(f"No lessons file at {path}. Nothing to read.")
        return 0
    print(f"{len(current)} active lesson(s) in {path}")
    if not current:
        return 0
    print()
    for l in sorted(current, key=lambda l: l.id):
        print(l.render())
        print()
    return 0


def cmd_list(args):
    path = _resolve_path(args)
    if not path:
        return 2
    try:
        lessons = load(path)
    except (ValueError, UnreadableFile) as e:
        print(f"error: {e}")
        return 7 if isinstance(e, UnreadableFile) else 2
    if not lessons:
        print(f"no lessons in {path}")
        return 0
    for l in sorted(lessons, key=lambda l: l.id):
        extra = f" ({l.retired})" if l.status != "active" and l.retired else ""
        state = ""
        if l.events:
            kind, date, _ = l.events[-1]
            state = f" [{kind} {date}]"
        print(f"{l.id} {l.status} {l.date} {l.rule}{extra}{state}")
    return 0


def cmd_add(args):
    path = _resolve_path(args)
    if not path:
        return 2
    rule, when, evidence = clean(args.rule), clean(args.when), clean(args.evidence)
    date = args.date or datetime.date.today().isoformat()
    if not DATE_FORM.match(date):
        print("error: date must be YYYY-MM-DD")
        return 2
    if not when:
        print("error: --when is required: the class of task where the rule applies")
        return 2
    if not evidence:
        print("error: --evidence is required: a pointer to where the rule was earned")
        return 2
    if len(when) > MAX_WHEN:
        print(f"error: --when is longer than {MAX_WHEN} characters")
        return 2
    if len(evidence) > MAX_EVIDENCE:
        print(f"error: --evidence is longer than {MAX_EVIDENCE} characters")
        return 2
    bad = validate_rule(rule)
    if bad:
        print(f"error: {bad}")
        return 2
    refused = refuse_secrets({"rule": rule, "when": when, "evidence": evidence})
    if refused:
        return refused

    try:
        ensure_writable(os.path.dirname(os.path.abspath(path)), [path])
        with file_lock(path):
            lessons = load(path)
            existing = active(lessons)
            dup, sim = find_duplicate(lessons, rule)
            if dup is not None:
                print(
                    f"refused: close to {dup.id} already (similarity {sim:.2f}). "
                    f'Confirm it with: lessons.py confirm {dup.id} --evidence "..." '
                    f"or fold it in with: lessons.py merge --from {dup.id} --into {dup.id} "
                    '--rule "..." --evidence "..."'
                )
                return 4
            if len(existing) + 1 > MAX_ACTIVE:
                print(f"refused: {len(existing)} active lessons, cap is {MAX_ACTIVE}.")
                room_help(lessons)
                return 5
            lesson = Lesson(next_id(lessons, archive_ids(path)), rule, when, evidence, date)
            saved, _ = persist(path, lessons + [lesson])
            if saved is None:
                room_help(lessons)
                return 5
            print(f"added {lesson.id} to {path}")
            return 0
    except UnreadableFile as e:
        print(f"error: {e}")
        return 7
    except ValueError as e:
        print(f"error: {e}")
        return 2
    except OSError as e:
        print(f"error: could not write to {path}: {e}; nothing was changed")
        return 7


def cmd_merge(args):
    path = _resolve_path(args)
    if not path:
        return 2
    try:
        ensure_writable(os.path.dirname(os.path.abspath(path)), [path])
        with file_lock(path):
            lessons = load(path)
            by_id = {l.id: l for l in lessons}
            src = by_id.get(args.source)
            if not src:
                print(f"error: {args.source} is not in {path}")
                return 2
            rule = clean(args.rule) if args.rule else src.rule
            when = clean(args.when) if args.when else src.when
            evidence = clean(args.evidence) if args.evidence else ""
            date = args.date or datetime.date.today().isoformat()
            if not DATE_FORM.match(date):
                print("error: date must be YYYY-MM-DD")
                return 2
            bad = validate_rule(rule)
            if bad:
                print(f"error: {bad}")
                return 2
            if len(when) > MAX_WHEN or len(evidence) > MAX_EVIDENCE:
                print("error: --when or --evidence is too long")
                return 2
            refused = refuse_secrets({"rule": rule, "when": when, "evidence": evidence})
            if refused:
                return refused

            if args.source == args.into:
                src.rule, src.when = rule, when
                if evidence:
                    src.evidence = (src.evidence + "; " + evidence) if src.evidence else evidence
                src.date = date
                src.flag = name_flag(src.rule, src.when, src.evidence)
                saved, _ = persist(path, lessons)
                if saved is None:
                    room_help(lessons)
                    return 5
                print(f"updated {src.id} in {path}")
                return 0

            dst = by_id.get(args.into)
            if not dst:
                print(f"error: {args.into} is not in {path}")
                return 2
            if dst.status != "active":
                print(f"error: {dst.id} is retired; merge into an active lesson")
                return 2
            dst.rule, dst.when = rule, when
            if evidence:
                dst.evidence = (dst.evidence + "; " + evidence) if dst.evidence else evidence
            dst.date = date
            dst.flag = name_flag(dst.rule, dst.when, dst.evidence)
            # The folded lesson moves to the archive with its number, so nothing disappears.
            src.status = "retired"
            src.retired = f"{date}, merged into {dst.id}"
            remaining = [l for l in lessons if l.id != src.id]
            saved, _ = persist(path, remaining, archive_extra=[src])
            if saved is None:
                room_help(remaining)
                return 5
            print(f"merged {src.id} into {dst.id} in {path}")
            return 0
    except UnreadableFile as e:
        print(f"error: {e}")
        return 7
    except ValueError as e:
        print(f"error: {e}")
        return 2
    except OSError as e:
        print(f"error: could not write to {path}: {e}; nothing was changed")
        return 7


def cmd_retire(args):
    path = _resolve_path(args)
    if not path:
        return 2
    try:
        ensure_writable(os.path.dirname(os.path.abspath(path)), [path])
        with file_lock(path):
            lessons = load(path)
            by_id = {l.id: l for l in lessons}
            lesson = by_id.get(args.id)
            if not lesson:
                print(f"error: {args.id} is not in {path}")
                return 2
            reason = clean(args.reason)
            if not reason:
                print("error: --reason is required: why the rule no longer holds")
                return 2
            refused = refuse_secrets({"reason": reason})
            if refused:
                return refused
            lesson.status = "retired"
            lesson.retired = f"{args.date or datetime.date.today().isoformat()}, {reason}"
            saved, _ = persist(path, lessons)
            if saved is None:
                room_help(lessons)
                return 5
            print(f"retired {lesson.id} in {path}")
            return 0
    except UnreadableFile as e:
        print(f"error: {e}")
        return 7
    except ValueError as e:
        print(f"error: {e}")
        return 2
    except OSError as e:
        print(f"error: could not write to {path}: {e}; nothing was changed")
        return 7


def _record_event(args, kind):
    """Record 'applied' or 'returned' for one lesson, only with evidence that points somewhere."""
    path = _resolve_path(args)
    if not path:
        return 2
    evidence = clean(args.evidence or "")
    date = args.date or datetime.date.today().isoformat()
    if not DATE_FORM.match(date):
        print("error: date must be YYYY-MM-DD")
        return 2
    try:
        given = datetime.date.fromisoformat(date)
    except ValueError:
        print(f"error: {date} is not a real calendar date; nothing was changed")
        return 2
    latest = latest_accepted_date()
    if given > latest:
        print(
            f"error: {date} is in the future (today is {latest.isoformat()}); a task that has "
            f"not happened yet cannot be counted, nothing was changed"
        )
        return 2
    if not evidence:
        print(
            f"error: --evidence is required: a pointer to where it showed (a transcript line, "
            f"command output or file). Without evidence {kind} is not counted."
        )
        return 2
    if (
        len(evidence) < MIN_EVENT_EVIDENCE
        or evidence.lower().strip(" .!") in PLACEHOLDER_EVIDENCE
    ):
        print(
            f"error: --evidence is too thin to count ({evidence!r}). Name where it showed: "
            "a transcript line, command output or file."
        )
        return 2
    if not EVIDENCE_POINTER.search(evidence):
        print(
            f"error: --evidence has no pointer to where it showed ({evidence!r}). Name a "
            "transcript line, command output or file; a bare claim is not counted."
        )
        return 2
    if len(evidence) > MAX_EVIDENCE:
        print(f"error: --evidence is longer than {MAX_EVIDENCE} characters")
        return 2
    refused = refuse_secrets({"evidence": evidence})
    if refused:
        return refused

    try:
        ensure_writable(os.path.dirname(os.path.abspath(path)), [path])
        with file_lock(path):
            lessons = load(path)
            by_id = {l.id: l for l in lessons}
            lesson = by_id.get(args.id)
            if not lesson:
                print(f"error: {args.id} is not in {path}")
                return 2
            if lesson.status != "active":
                print(f"error: {lesson.id} is retired; {kind} is only recorded for an active lesson")
                return 2
            lesson.events.append((kind, date, evidence))
            saved, _ = persist(path, lessons)
            if saved is None:
                room_help(lessons)
                return 5
            print(f"marked {lesson.id} {kind} on {date} in {path}")
            return 0
    except UnreadableFile as e:
        print(f"error: {e}")
        return 7
    except ValueError as e:
        print(f"error: {e}")
        return 2
    except OSError as e:
        print(f"error: could not write to {path}: {e}; nothing was changed")
        return 7


def cmd_confirm(args):
    """Mark an active lesson as met again: update its date and keep a confirmed line."""
    path = _resolve_path(args)
    if not path:
        return 2
    evidence = clean(args.evidence or "")
    date = args.date or datetime.date.today().isoformat()
    if not DATE_FORM.match(date):
        print("error: date must be YYYY-MM-DD")
        return 2
    try:
        given = datetime.date.fromisoformat(date)
    except ValueError:
        print(f"error: {date} is not a real calendar date; nothing was changed")
        return 2
    latest = latest_accepted_date()
    if given > latest:
        print(f"error: {date} is in the future (today is {latest.isoformat()}); nothing was changed")
        return 2
    if not evidence:
        print("error: --evidence is required: where the same rule was met again")
        return 2
    if len(evidence) < MIN_EVENT_EVIDENCE or evidence.lower().strip(" .!") in PLACEHOLDER_EVIDENCE:
        print(f"error: --evidence is too thin to count ({evidence!r}). Name the session or file where it showed.")
        return 2
    if not EVIDENCE_POINTER.search(evidence):
        print(f"error: --evidence has no pointer to where it showed ({evidence!r}).")
        return 2
    if len(evidence) > MAX_EVIDENCE:
        print(f"error: --evidence is longer than {MAX_EVIDENCE} characters")
        return 2
    refused = refuse_secrets({"evidence": evidence})
    if refused:
        return refused
    try:
        ensure_writable(os.path.dirname(os.path.abspath(path)), [path])
        with file_lock(path):
            lessons = load(path)
            by_id = {l.id: l for l in lessons}
            lesson = by_id.get(args.id)
            if not lesson:
                print(f"error: {args.id} is not in {path}")
                return 2
            if lesson.status != "active":
                print(f"error: {lesson.id} is retired; only an active lesson can be confirmed")
                return 2
            if any(text == evidence for _, text in lesson.confirmed):
                print(f"{lesson.id} already carries this confirmation; nothing was changed")
                return 0
            lesson.confirmed.append((date, evidence))
            lesson.date = date
            saved, _ = persist(path, lessons)
            if saved is None:
                room_help(lessons)
                return 5
            print(f"confirmed {lesson.id} on {date} in {path}")
            return 0
    except UnreadableFile as e:
        print(f"error: {e}")
        return 7
    except ValueError as e:
        print(f"error: {e}")
        return 2
    except OSError as e:
        print(f"error: could not write to {path}: {e}; nothing was changed")
        return 7


def cmd_applied(args):
    return _record_event(args, "applied")


def cmd_returned(args):
    return _record_event(args, "returned")


def build_parser():
    p = argparse.ArgumentParser(description="Lessons file for postmortem-this.")
    p.add_argument("--lessons", default=None, help="path to the lessons file")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("read", help="print active lessons, for the start of a run")
    sub.add_parser("list", help="one line per lesson, including retired ones")

    a = sub.add_parser("add", help="add a rule in If X, then Y form (or its local equivalent)")
    a.add_argument("--rule", required=True)
    a.add_argument("--when", required=True)
    a.add_argument("--evidence", required=True)
    a.add_argument("--date", default=None)

    c = sub.add_parser("confirm", help="mark a lesson as met again: update its date, keep the evidence")
    c.add_argument("id")
    c.add_argument("--evidence", default=None)
    c.add_argument("--date", default=None)

    for name, help_text in (
        ("applied", "record that a lesson was applied, with evidence"),
        ("returned", "record that the fault behind a lesson came back, with evidence"),
    ):
        e = sub.add_parser(name, help=help_text)
        e.add_argument("id")
        e.add_argument("--evidence", default=None)
        e.add_argument("--date", default=None)

    m = sub.add_parser("merge", help="fold one lesson into another, or update one in place")
    m.add_argument("--from", dest="source", required=True)
    m.add_argument("--into", required=True)
    m.add_argument("--rule", default=None)
    m.add_argument("--when", default=None)
    m.add_argument("--evidence", default=None)
    m.add_argument("--date", default=None)

    r = sub.add_parser("retire", help="mark a lesson retired with a reason")
    r.add_argument("id")
    r.add_argument("--reason", required=True)
    r.add_argument("--date", default=None)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return {
        "read": cmd_read,
        "list": cmd_list,
        "add": cmd_add,
        "confirm": cmd_confirm,
        "applied": cmd_applied,
        "returned": cmd_returned,
        "merge": cmd_merge,
        "retire": cmd_retire,
    }[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
