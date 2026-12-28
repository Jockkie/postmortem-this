#!/usr/bin/env python3
"""Set up and maintain the shared postmortem-this wiki.

    python3 scripts/wiki.py candidates
    python3 scripts/wiki.py init --path <folder> --language nl [--yes] [--replace]
    python3 scripts/wiki.py status
    python3 scripts/wiki.py report <report.md> [--name name.md] [--yes]
    python3 scripts/wiki.py adopt <project>/.postmortem-this/lessons.md [--yes] [--keep-old]
    python3 scripts/wiki.py adopt-folder <projects-folder> [--yes] [--replace-old]
    python3 scripts/wiki.py index

The wiki is a folder of plain markdown files the user owns: index.md, lessons.md and
reports/. Its location is remembered once in ~/.postmortem-this/config.json (override with
POSTMORTEM_THIS_HOME or POSTMORTEM_THIS_CONFIG), outside any project, so every harness on
the same computer finds the same place. Nothing is created or changed without --yes; without
it the command prints exactly what it would do and exits 2.

Exit codes: 0 ok, 2 bad input or consent missing, 3 secret refused, 7 unreadable, read-only
or unconfigured.
"""

import argparse
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _guard import scan
from _lang import (
    INDEX_TEXT,
    LESSON_HEADER,
    POINTER_TEXT,
    SUPPORTED_WIKI_LANGUAGES,
    normalize_lang,
    text_for,
)
import check_report
from _store import (
    MARKER_START,
    REPORTS_END,
    REPORTS_START,
    UnreadableFile,
    atomic_write,
    config_path,
    ensure_writable,
    file_lock,
    load_config,
    prepare_index,
    prepare_reports_index,
    read_text,
    render_index,
    save_config,
    wiki_paths,
)
import lessons as lessons_mod

MAX_NAME = 120


def _fail(message, code=2):
    print(f"error: {message}")
    return code


def find_candidates(home=None):
    """Look (read-only) for existing note vaults or folders in the usual places."""
    home = home or os.path.expanduser("~")
    roots = [
        os.path.join(home, "Library", "Mobile Documents", "iCloud~md~obsidian", "Documents"),
        os.path.join(home, "Library", "Mobile Documents", "com~apple~CloudDocs"),
        os.path.join(home, "Obsidian"),
        os.path.join(home, "Notes"),
        os.path.join(home, "Documents"),
    ]
    found = []
    seen = set()

    def scan(folder, depth):
        try:
            entries = sorted(os.listdir(folder))
        except OSError:
            return
        has_obsidian = ".obsidian" in entries
        if has_obsidian:
            if folder not in seen:
                seen.add(folder)
                found.append((folder, "obsidian vault"))
            return
        markdown = [e for e in entries if e.endswith(".md") and not e.startswith(".")]
        if markdown and folder not in seen and not folder.startswith(
            os.path.join(home, "Library", "Mobile Documents", "com~apple~CloudDocs")
        ):
            seen.add(folder)
            found.append((folder, f"{len(markdown)} markdown note(s)"))
        if depth <= 0:
            return
        for entry in entries:
            if entry.startswith("."):
                continue
            child = os.path.join(folder, entry)
            if os.path.isdir(child) and not os.path.islink(child):
                scan(child, depth - 1)

    for root in roots:
        if os.path.isdir(root):
            scan(root, 1)
    return found


def cmd_candidates(args):
    found = find_candidates()
    if not found:
        print("no existing vault or notes folder found in the usual places")
        print("suggest a new folder of plain markdown files, for example ~/postmortem-this-wiki")
        return 0
    print(f"{len(found)} candidate folder(s); pick one with the user before writing anything:")
    for path, why in found:
        print(f"  {path} ({why})")
    print("propose an own subfolder inside one of these, for example <vault>/postmortem-this")
    return 0


def _check_target(wiki_dir, replace=False):
    """Raise UnreadableFile when the target would clobber files we did not write."""
    paths = wiki_paths(wiki_dir)
    if os.path.exists(wiki_dir) and not os.path.isdir(wiki_dir):
        raise UnreadableFile(f"{wiki_dir} exists and is not a folder")
    index = read_text(paths["index"])
    if index is not None and MARKER_START not in index and not replace:
        raise UnreadableFile(
            f"{paths['index']} already exists and was not written by postmortem-this; "
            "choose an empty subfolder or pass --replace"
        )
    lessons_text = read_text(paths["lessons"])
    if lessons_text is not None:
        try:
            lessons_mod.load(paths["lessons"])
        except ValueError as e:
            raise UnreadableFile(
                f"{paths['lessons']} exists and is not a lessons file ({e}); choose another folder"
            )


def cmd_init(args):
    if not args.path:
        return _fail("--path is required: the folder where the wiki should live")
    wiki_dir = os.path.abspath(os.path.expanduser(args.path))
    lang = normalize_lang(args.language)
    if args.language and lang != args.language.lower().replace("_", "-").split("-")[0]:
        return _fail(
            f"language {args.language!r} is not supported; choose one of "
            + ", ".join(SUPPORTED_WIKI_LANGUAGES)
        )
    paths = wiki_paths(wiki_dir)
    cfg_path = config_path()
    try:
        existing = load_config()
    except UnreadableFile as e:
        return _fail(f"{e}", 7)
    same = bool(existing and os.path.abspath(existing.get("wiki", "")) == wiki_dir)
    if existing and not same and not args.replace:
        return _fail(
            f"a wiki is already configured at {existing['wiki']}; pass --replace to move it "
            f"to {wiki_dir}, or init {existing['wiki']}"
        )
    try:
        _check_target(wiki_dir, replace=args.replace)
    except UnreadableFile as e:
        return _fail(str(e), 7)

    if not args.yes:
        print(f"About to set up the postmortem-this wiki at exactly: {wiki_dir}")
        print(f"  create {paths['index']} (index, six-part overview in {lang})")
        print(f"  create {paths['lessons']} (empty lessons file, header in {lang})")
        print(f"  create {paths['reports']}/ (saved reports, your choice per report)")
        print(f"  write {cfg_path} with the wiki path and language {lang}")
        print("Nothing was changed. Ask the user to confirm this exact path, then rerun with --yes.")
        return 2

    try:
        os.makedirs(wiki_dir, exist_ok=True)
        os.makedirs(paths["reports"], exist_ok=True)
        with file_lock(paths["lessons"]):
            current = lessons_mod.load(paths["lessons"])
            if read_text(paths["lessons"]) is None:
                atomic_write(paths["lessons"], lessons_mod.dump([], lang))
            index_existing = read_text(paths["index"])
            if index_existing is None:
                atomic_write(paths["index"], render_index(current, wiki_dir, lang))
            else:
                new_index = prepare_index(wiki_dir, current, lang)
                if new_index is not None:
                    atomic_write(paths["index"], new_index)
            data = dict(existing or {})
            data.update(
                {
                    "wiki": wiki_dir,
                    "language": lang,
                    "version": 2,
                    "created": data.get("created") or datetime.date.today().isoformat(),
                    "outcomes": data.get("outcomes") or "postmortem",
                }
            )
            save_config(data)
    except UnreadableFile as e:
        return _fail(str(e), 7)
    except OSError as e:
        return _fail(f"could not set up the wiki at {wiki_dir}: {e}; nothing was changed")

    print(f"wiki ready at {wiki_dir} (language {lang})")
    print(f"  index: {paths['index']}")
    print(f"  lessons: {paths['lessons']}")
    print(f"  config: {cfg_path}")
    return 0


def cmd_status(args):
    try:
        config = load_config()
    except UnreadableFile as e:
        return _fail(str(e), 7)
    if not config:
        print(f"no wiki configured (looked for {config_path()})")
        print("Ask the user where their notes live, then run wiki.py init --path <folder> --yes")
        return 7
    wiki_dir = config["wiki"]
    paths = wiki_paths(wiki_dir)
    lang = normalize_lang(config.get("language", "en"))
    try:
        lessons_list = lessons_mod.load(paths["lessons"])
    except UnreadableFile as e:
        return _fail(str(e), 7)
    except ValueError as e:
        return _fail(f"{e}", 2)
    active = [l for l in lessons_list if l.status == "active"]
    reports = 0
    if os.path.isdir(paths["reports"]):
        reports = len([n for n in os.listdir(paths["reports"]) if n.endswith(".md")])
    print(f"wiki: {wiki_dir}")
    print(f"language: {lang}")
    print(f"config: {config_path()}")
    print(f"index: {paths['index']} ({'present' if os.path.exists(paths['index']) else 'missing'})")
    print(f"lessons: {len(active)} active, {len(lessons_list) - len(active)} retired")
    print(f"outcomes: {config.get('outcomes', 'postmortem')} (when applied and returned are recorded)")
    print(f"reports: {reports}")
    return 0


def _safe_name(name):
    base = os.path.basename(name.strip())
    base = re.sub(r"[^A-Za-z0-9._ -]+", "-", base).strip(" -.")
    if not base.endswith(".md"):
        base += ".md"
    if len(base) > MAX_NAME:
        stem, ext = base[:-3], ".md"
        base = stem[: MAX_NAME - 3] + ext
    return base


def _update_index_reports(wiki_dir, lang):
    index_path = wiki_paths(wiki_dir)["index"]
    existing = read_text(index_path)
    if existing is None:
        return
    if REPORTS_START not in existing or REPORTS_END not in existing:
        return
    new = prepare_reports_index(wiki_dir, lang)
    if new is not None:
        atomic_write(index_path, new)


def cmd_report(args):
    try:
        config = load_config()
    except UnreadableFile as e:
        return _fail(str(e), 7)
    if not config:
        return _fail("no wiki configured; run wiki.py init first, after the user agrees", 7)
    source = os.path.abspath(os.path.expanduser(args.file))
    try:
        text = read_text(source)
    except UnreadableFile as e:
        return _fail(str(e), 7)
    if text is None:
        return _fail(f"{source} does not exist")
    problems, _, _ = check_report.check(text)
    if problems:
        print(f"refused: {source} does not pass check_report.py:")
        for p in problems:
            print(f"- {p}")
        return 2
    hits = scan(text)
    if hits:
        return _fail(f"{source} contains what looks like a {hits[0][0]} ({hits[0][1]})", 3)

    wiki_dir = config["wiki"]
    paths = wiki_paths(wiki_dir)
    name = _safe_name(args.name or source)
    target = os.path.join(paths["reports"], name)
    try:
        existing = read_text(target)
    except UnreadableFile as e:
        return _fail(str(e), 7)
    if existing is not None:
        if existing == text:
            print(f"{target} already holds this report")
            return 0
        return _fail(f"{target} already exists with other content; choose --name")

    if not args.yes:
        print(f"About to save the report into the wiki: {target}")
        print(f"and add it to {paths['index']}")
        print(
            "Nothing was changed. Ask the user whether the report goes in the wiki or stays "
            f"only in the project; rerun with --yes if it goes in the wiki."
        )
        return 2

    try:
        ensure_writable(wiki_dir, [paths["lessons"], paths["index"]])
        ensure_writable(paths["reports"], [target])
        with file_lock(paths["lessons"]):
            atomic_write(target, text)
            _update_index_reports(wiki_dir, normalize_lang(config.get("language", "en")))
    except UnreadableFile as e:
        return _fail(str(e), 7)
    except OSError as e:
        return _fail(f"could not save the report to {target}: {e}; nothing was changed", 7)
    print(f"saved report to {target}")
    return 0


def pointer_stub(wiki_dir, lang="en"):
    """The text left behind in an old project lessons file after adopt."""
    paths = wiki_paths(wiki_dir)
    code = normalize_lang(lang)
    if code == "nl":
        return (
            "# Lessen verplaatst\n\n"
            "De lessen uit dit bestand staan nu in de gedeelde postmortem-this-wiki:\n\n"
            f"- index: `{paths['index']}`\n"
            f"- lessen: `{paths['lessons']}`\n\n"
            "Lees eerst de index. Dit bestand wordt niet meer bijgewerkt.\n"
        )
    return (
        "# Lessons moved\n\n"
        "The lessons from this file now live in the shared postmortem-this wiki:\n\n"
        f"- index: `{paths['index']}`\n"
        f"- lessons: `{paths['lessons']}`\n\n"
        "Read the index first. This file is no longer updated.\n"
    )


def cmd_adopt(args):
    try:
        config = load_config()
    except UnreadableFile as e:
        return _fail(str(e), 7)
    if not config:
        return _fail("no wiki configured; run wiki.py init first, after the user agrees", 7)
    source = os.path.abspath(os.path.expanduser(args.file))
    try:
        old = lessons_mod.load(source)
    except UnreadableFile as e:
        return _fail(str(e), 7)
    except ValueError as e:
        return _fail(str(e), 2)
    wiki_dir = config["wiki"]
    paths = wiki_paths(wiki_dir)
    lang = normalize_lang(config.get("language", "en"))
    if not old:
        print(f"{source} holds no lessons to adopt")
        return 0

    try:
        current = lessons_mod.load(paths["lessons"])
    except (UnreadableFile, ValueError) as e:
        return _fail(str(e), 7)

    plan = _adopt_plan(current, old)

    if not args.yes:
        print(f"About to adopt lessons from {source} into {paths['lessons']}:")
        for lesson, hit in plan:
            if hit:
                print(f"  {lesson.id} already present as {hit.id}: {lesson.rule}")
            else:
                flag = _flag_text(lesson)
                extra = " (will be flagged: mentions a client or project name)" if flag else ""
                print(f"  {lesson.id} will be added{extra}: {lesson.rule}")
        print(
            f"  {source} will be replaced by a short pointer to {paths['index']}"
            if not args.keep_old
            else f"  {source} will be left unchanged (--keep-old)"
        )
        print("Nothing was changed. Ask the user to confirm, then rerun with --yes.")
        return 2

    added, skipped, flagged = [], [], []
    try:
        ensure_writable(wiki_dir, [paths["lessons"], paths["index"]])
        if not args.keep_old:
            ensure_writable(os.path.dirname(source), [source])
        with file_lock(paths["lessons"]):
            lessons_list = lessons_mod.load(paths["lessons"])
            reserved = lessons_mod.archive_ids(paths["lessons"])
            # Recheck inside the lock: a concurrent writer may have added the same rule.
            for lesson, _ in _adopt_plan(lessons_list, old):
                hit = None
                for existing in lessons_mod.active(lessons_list):
                    if lessons_mod.similarity(lesson.rule, existing.rule) >= lessons_mod.DUP_THRESHOLD:
                        hit = existing
                        break
                if hit:
                    skipped.append((lesson.id, hit.id))
                    continue
                flag = _flag_text(lesson)
                new = lessons_mod.Lesson(
                    lessons_mod.next_id(lessons_list, reserved),
                    lesson.rule,
                    lesson.when,
                    lesson.evidence,
                    lesson.date or datetime.date.today().isoformat(),
                    flag=flag,
                )
                lessons_list.append(new)
                added.append((lesson.id, new.id))
                if flag:
                    flagged.append(new.id)
            lessons_mod.save(paths["lessons"], lessons_list, lang)
            index_path = paths["index"]
            new_index = prepare_index(wiki_dir, lessons_list, lang)
            if new_index is not None:
                atomic_write(index_path, new_index)
            if not args.keep_old:
                atomic_write(source, pointer_stub(wiki_dir, lang))
    except UnreadableFile as e:
        return _fail(str(e), 7)
    except OSError as e:
        return _fail(f"could not adopt lessons into {paths['lessons']}: {e}; nothing was changed", 7)

    for old_id, new_id in added:
        note = " (flagged: mentions a client or project name)" if new_id in flagged else ""
        print(f"adopted {old_id} as {new_id}{note}")
    for old_id, existing_id in skipped:
        print(f"skipped {old_id}: already present as {existing_id}")
    if not args.keep_old:
        print(f"left a pointer to {paths['index']} in {source}")
    return 0


def _adopt_plan(current, old):
    """Pairs (lesson, hit) for each old lesson; hit is the active lesson with the same rule."""
    plan = []
    for lesson in old:
        hit = None
        for existing in lessons_mod.active(current):
            if lessons_mod.similarity(lesson.rule, existing.rule) >= lessons_mod.DUP_THRESHOLD:
                hit = existing
                break
        plan.append((lesson, hit))
    return plan


def _flag_text(lesson):
    return lessons_mod.name_flag(lesson.rule, lesson.when, lesson.evidence)


def _find_v01_lessons(folder):
    """v0.1 lessons files in the folder itself and in each project folder directly inside it."""
    found = []

    def check(project_dir):
        meta = os.path.join(project_dir, ".postmortem-this")
        path = os.path.join(meta, "lessons.md")
        placeholder = os.path.join(meta, ".lessons.md.icloud")
        if (os.path.exists(path) or os.path.exists(placeholder)) and path not in found:
            found.append(path)

    check(folder)
    try:
        entries = sorted(os.listdir(folder))
    except OSError as e:
        raise UnreadableFile(f"{folder} could not be listed: {e}")
    for entry in entries:
        if entry.startswith("."):
            continue
        child = os.path.join(folder, entry)
        if os.path.isdir(child) and not os.path.islink(child):
            check(child)
    return found


def cmd_adopt_folder(args):
    try:
        config = load_config()
    except UnreadableFile as e:
        return _fail(str(e), 7)
    if not config:
        return _fail("no wiki configured; run wiki.py init first, after the user agrees", 7)
    folder = os.path.abspath(os.path.expanduser(args.folder))
    if not os.path.isdir(folder):
        return _fail(f"{folder} is not a folder")
    try:
        files = _find_v01_lessons(folder)
    except UnreadableFile as e:
        return _fail(f"{e}; nothing was changed", 7)
    if not files:
        print(f"no v0.1 lessons files under {folder}")
        return 0
    wiki_dir = config["wiki"]
    paths = wiki_paths(wiki_dir)
    lang = normalize_lang(config.get("language", "en"))

    sources = []
    for path in files:
        try:
            sources.append((path, lessons_mod.load(path)))
        except UnreadableFile as e:
            return _fail(f"{e}; nothing was changed", 7)
        except ValueError as e:
            return _fail(f"{path}: {e}; nothing was changed", 2)
    try:
        current = lessons_mod.load(paths["lessons"])
    except (UnreadableFile, ValueError) as e:
        return _fail(str(e), 7)

    def plan_for(base):
        pool = list(lessons_mod.active(base))
        plan = []
        for path, old in sources:
            entries = []
            for lesson in old:
                hit = None
                for existing in pool:
                    if lessons_mod.similarity(lesson.rule, existing.rule) >= lessons_mod.DUP_THRESHOLD:
                        hit = existing
                        break
                entries.append((lesson, hit))
                if hit is None:
                    pool.append(lesson)
            plan.append((path, entries))
        return plan

    if not args.yes:
        print(f"About to adopt v0.1 lessons from {len(files)} file(s) under {folder} into {paths['lessons']}:")
        for path, entries in plan_for(current):
            if not entries:
                print(f"  {path}: no lessons")
                continue
            for lesson, hit in entries:
                if hit:
                    print(f"  {lesson.id} from {path} already present as {hit.id}: {lesson.rule}")
                else:
                    extra = " (will be flagged: mentions a client or project name)" if _flag_text(lesson) else ""
                    print(f"  {lesson.id} from {path} will be added{extra}: {lesson.rule}")
        print(
            "  old files will be replaced by a short pointer to the shared wiki"
            if args.replace_old
            else "  old files are left as they are"
        )
        print("Nothing was changed. Ask the user to confirm, then rerun with --yes.")
        return 2

    added, skipped, flagged = [], [], []
    try:
        ensure_writable(wiki_dir, [paths["lessons"], paths["index"]])
        if args.replace_old:
            for path, _ in sources:
                ensure_writable(os.path.dirname(path), [path])
        with file_lock(paths["lessons"]):
            lessons_list = lessons_mod.load(paths["lessons"])
            reserved = lessons_mod.archive_ids(paths["lessons"])
            # Recompute the whole plan inside the lock, so a concurrent writer is never overwritten.
            for path, entries in plan_for(lessons_list):
                for lesson, hit in entries:
                    if hit:
                        skipped.append((lesson.id, hit.id, path))
                        continue
                    flag = _flag_text(lesson)
                    new = lessons_mod.Lesson(
                        lessons_mod.next_id(lessons_list, reserved),
                        lesson.rule,
                        lesson.when,
                        lesson.evidence,
                        lesson.date or datetime.date.today().isoformat(),
                        flag=flag,
                    )
                    lessons_list.append(new)
                    added.append((lesson.id, new.id, path))
                    if flag:
                        flagged.append(new.id)
            if added:
                lessons_mod.save(paths["lessons"], lessons_list, lang)
                new_index = prepare_index(wiki_dir, lessons_list, lang)
                if new_index is not None:
                    atomic_write(paths["index"], new_index)
            if args.replace_old:
                for path, entries in plan_for(lessons_list):
                    if entries:
                        atomic_write(path, pointer_stub(wiki_dir, lang))
    except UnreadableFile as e:
        return _fail(f"{e}; nothing was changed", 7)
    except OSError as e:
        return _fail(f"could not adopt lessons into {paths['lessons']}: {e}; nothing was changed", 7)

    for old_id, new_id, path in added:
        note = " (flagged: mentions a client or project name)" if new_id in flagged else ""
        print(f"adopted {old_id} as {new_id} from {path}{note}")
    for old_id, existing_id, path in skipped:
        print(f"skipped {old_id} from {path}: already present as {existing_id}")
    if not args.replace_old:
        print(f"old files left unchanged under {folder}")
    return 0


def cmd_index(args):
    try:
        config = load_config()
    except UnreadableFile as e:
        return _fail(str(e), 7)
    if not config:
        return _fail("no wiki configured; run wiki.py init first, after the user agrees", 7)
    wiki_dir = config["wiki"]
    paths = wiki_paths(wiki_dir)
    lang = normalize_lang(config.get("language", "en"))
    try:
        lessons_list = lessons_mod.load(paths["lessons"])
        ensure_writable(wiki_dir, [paths["index"]])
        with file_lock(paths["lessons"]):
            existing = read_text(paths["index"])
            if existing is None:
                atomic_write(paths["index"], render_index(lessons_list, wiki_dir, lang))
            else:
                new = prepare_index(wiki_dir, lessons_list, lang)
                if new is None:
                    return _fail(
                        f"{paths['index']} has no postmortem-this markers; left untouched", 7
                    )
                atomic_write(paths["index"], new)
    except UnreadableFile as e:
        return _fail(str(e), 7)
    except ValueError as e:
        return _fail(f"{e}", 2)
    except OSError as e:
        return _fail(f"could not rebuild {paths['index']}: {e}; nothing was changed", 7)
    print(f"index rebuilt: {paths['index']}")
    return 0


def cmd_pointer_preview(args):
    idx = args.index or os.path.join(os.path.abspath(args.wiki), "index.md")
    lang = normalize_lang(args.language)
    print(POINTER_TEXT[lang].format(index=idx))
    return 0


def build_parser():
    p = argparse.ArgumentParser(description="Shared wiki for postmortem-this.")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("candidates", help="list existing vaults or notes folders, read-only")
    sub.add_parser("status", help="show the configured wiki")

    i = sub.add_parser("init", help="set up the wiki folder after the user agreed")
    i.add_argument("--path", default=None)
    i.add_argument("--language", default=None)
    i.add_argument("--yes", action="store_true")
    i.add_argument("--replace", action="store_true")

    r = sub.add_parser("report", help="save a checked report into the wiki")
    r.add_argument("file")
    r.add_argument("--name", default=None)
    r.add_argument("--yes", action="store_true")

    a = sub.add_parser("adopt", help="move a v0.1 project lessons file into the wiki")
    a.add_argument("file")
    a.add_argument("--yes", action="store_true")
    a.add_argument("--keep-old", action="store_true")

    af = sub.add_parser("adopt-folder", help="adopt v0.1 lessons files from a folder of projects")
    af.add_argument("folder")
    af.add_argument("--yes", action="store_true")
    af.add_argument("--replace-old", action="store_true")

    sub.add_parser("index", help="rebuild index.md from lessons.md and reports")

    t = sub.add_parser("pointer-text", help="print the pointer block for a language")
    t.add_argument("--language", default="en")
    t.add_argument("--index", default=None)
    t.add_argument("--wiki", default="~/.postmortem-this-wiki")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return {
        "candidates": cmd_candidates,
        "status": cmd_status,
        "init": cmd_init,
        "report": cmd_report,
        "adopt": cmd_adopt,
        "adopt-folder": cmd_adopt_folder,
        "index": cmd_index,
        "pointer-text": cmd_pointer_preview,
    }[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
