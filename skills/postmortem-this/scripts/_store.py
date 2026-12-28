"""Fixed config location, safe file reads and writes, locking and the wiki index.

The wiki location lives outside any project so every harness on the same computer finds it:
~/.postmortem-this/config.json (override with POSTMORTEM_THIS_HOME or POSTMORTEM_THIS_CONFIG).
"""

import contextlib
import errno
import hashlib
import json
import os
import re
import tempfile

try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX fallback
    fcntl = None

from _lang import INDEX_TEXT, normalize_lang, text_for

MARKER_START = "<!-- postmortem-this:lessons -->"
MARKER_END = "<!-- /postmortem-this:lessons -->"
REPORTS_START = "<!-- postmortem-this:reports -->"
REPORTS_END = "<!-- /postmortem-this:reports -->"
PROGRESS_START = "<!-- postmortem-this:progress -->"
PROGRESS_END = "<!-- /postmortem-this:progress -->"
MAX_PROGRESS_ROWS = 5
MAX_PROGRESS_EVIDENCE = 90
MAX_PROGRESS_DATES = 3
MAX_INDEX_REPORTS = 10
ARCHIVE_NAME = "lessons-archive.md"


class UnreadableFile(Exception):
    """A file exists but cannot be read, or an iCloud placeholder is not downloaded."""


def config_home():
    return os.environ.get("POSTMORTEM_THIS_HOME") or os.path.join(
        os.path.expanduser("~"), ".postmortem-this"
    )


def config_path(explicit=None):
    return explicit or os.environ.get("POSTMORTEM_THIS_CONFIG") or os.path.join(
        config_home(), "config.json"
    )


def read_text(path):
    """Read a UTF-8 file. Return None when it does not exist. Raise UnreadableFile otherwise.

    A missing file with an .icloud sibling is an undownloaded iCloud file, not an empty wiki.
    A zero-byte existing file is suspicious for the same reason and is never overwritten.
    """
    folder, name = os.path.dirname(path), os.path.basename(path)
    placeholder = os.path.join(folder, "." + name + ".icloud")
    if not os.path.exists(path) and os.path.exists(placeholder):
        raise UnreadableFile(
            f"{path} is an iCloud placeholder ({placeholder}) that is not downloaded; "
            "open or download it in Finder first"
        )
    if not os.path.exists(path):
        return None
    if os.path.isdir(path):
        raise UnreadableFile(f"{path} is a directory, not a file")
    try:
        size = os.path.getsize(path)
    except OSError as e:
        raise UnreadableFile(f"{path} could not be inspected: {e}")
    if size == 0:
        raise UnreadableFile(
            f"{path} exists but is empty (0 bytes); it may be an undownloaded iCloud file; "
            "not treating it as an empty wiki and not overwriting it"
        )
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except UnicodeDecodeError as e:
        raise UnreadableFile(f"{path} is not valid UTF-8: {e}")
    except OSError as e:
        raise UnreadableFile(
            f"{path} could not be read: {e}. If the file lives in iCloud Drive or another "
            "sync folder, open or download it first so its content is on this computer"
        )


def ensure_writable(folder, files=()):
    """Raise OSError before the first write when the folder or an existing file is read-only.

    Without this, a read-only wiki folder only fails when the temp file is created, after the
    command has decided what to do. The probe fails instead, so the caller can say plainly
    that nothing was changed. A folder that does not exist yet is left to atomic_write.
    """
    folder = os.path.abspath(folder)
    if not os.path.isdir(folder):
        return
    try:
        fd, probe = tempfile.mkstemp(prefix=".postmortem-this-write-probe.", dir=folder)
    except OSError as e:
        raise OSError(e.errno or errno.EACCES, f"cannot write in {folder} ({e.strerror})") from e
    os.close(fd)
    os.unlink(probe)
    for path in files:
        if os.path.exists(path) and not os.access(path, os.W_OK):
            raise OSError(errno.EACCES, f"{path} is not writable")


def atomic_write(path, text, encoding="utf-8"):
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="." + os.path.basename(path) + ".", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding=encoding) as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def lock_dir():
    """Folder for lock files, kept outside every wiki and every project."""
    return os.environ.get("POSTMORTEM_THIS_LOCK_DIR") or os.path.join(config_home(), "locks")


def lock_path(path):
    """Lock file for path, named by a hash of its absolute path.

    The lock lives under the config home (~/.postmortem-this/locks) so a locked wiki shows no
    lessons.md.lock next to the notes. The name is stable per target, so every process that
    writes the same file uses the same lock.
    """
    target = os.path.abspath(path)
    digest = hashlib.sha256(target.encode("utf-8")).hexdigest()[:24]
    return os.path.join(lock_dir(), digest + ".lock")


@contextlib.contextmanager
def file_lock(path):
    """Exclusive lock for read-modify-write on path, so concurrent writers do not lose work."""
    lock_path_ = lock_path(path)
    folder = os.path.dirname(os.path.abspath(lock_path_))
    os.makedirs(folder, exist_ok=True)
    handle = open(lock_path_, "a+")
    try:
        if fcntl is not None:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        yield
    finally:
        if fcntl is not None:
            with contextlib.suppress(OSError):
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        handle.close()


def load_config(explicit=None):
    path = config_path(explicit)
    text = read_text(path)
    if text is None:
        return None
    try:
        data = json.loads(text)
    except ValueError as e:
        raise UnreadableFile(f"{path} is not valid JSON: {e}")
    if not isinstance(data, dict) or not data.get("wiki"):
        raise UnreadableFile(f"{path} has no wiki path")
    return data


def save_config(data, explicit=None):
    path = config_path(explicit)
    atomic_write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def wiki_language(config=None):
    if config is None:
        config = load_config()
    return normalize_lang((config or {}).get("language", "en"))


def wiki_paths(wiki_dir):
    """The fixed file layout of a wiki folder."""
    return {
        "index": os.path.join(wiki_dir, "index.md"),
        "lessons": os.path.join(wiki_dir, "lessons.md"),
        "reports": os.path.join(wiki_dir, "reports"),
    }


def archive_count(wiki_dir):
    """How many retired lessons sit in lessons-archive.md next to lessons.md, if any.

    Raises UnreadableFile when the archive exists but cannot be read, so a writer never
    rebuilds the index from a half-read archive.
    """
    path = os.path.join(wiki_dir, ARCHIVE_NAME)
    text = read_text(path)
    if not text:
        return 0
    return len(re.findall(r"^##\s+L-\d{3}\b", text, re.M))


def lesson_lines(lessons, lang="en", wiki_dir=None):
    active = [l for l in lessons if l.status == "active"]
    header = text_for(INDEX_TEXT, lang, "lessons", count=len(active))
    lines = [header, ""]
    for l in sorted(active, key=lambda x: x.id):
        when = " ".join((l.when or "").split())
        if len(when) > 110:
            when = when[:107].rstrip() + "..."
        line = f"- {l.id} {l.rule} (when: {when})".rstrip()
        if getattr(l, "flag", ""):
            line += " [flagged]"
        lines.append(line)
    if not active:
        lines.append(text_for(INDEX_TEXT, lang, "no_lessons"))
    if wiki_dir:
        retired = archive_count(wiki_dir)
        if retired:
            lines.append(text_for(INDEX_TEXT, lang, "archive", count=retired))
    return "\n".join(lines)


def _clip(text, limit):
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def progress_state(lesson):
    """Return (kind, date, evidence) of the last recorded outcome, or untested.

    kind is "applied", "returned" or "untested". The order of the events in lessons.md is
    the chronology: a new mark is appended, so the last event decides the state. A returned
    fault counts over an earlier applied mark on the same day.
    """
    events = getattr(lesson, "events", None) or []
    if not events:
        return "untested", "", ""
    kind, date, evidence = events[-1]
    return kind, date, evidence


def _applied_dates(lesson):
    events = getattr(lesson, "events", None) or []
    if not events or events[-1][0] != "applied":
        return []
    dates = []
    for kind, date, _ in events:
        if kind == "applied" and date not in dates:
            dates.append(date)
    return dates[-MAX_PROGRESS_DATES:]


def progress_lines(lessons, lang="en"):
    """Short progress block for the index: returned first, then applied, then untested.

    Only evidence recorded in lessons.md counts: a lesson with no applied or returned mark is
    listed as not tested yet ("too early to tell"), never as "did not come back". There is
    no count, score or streak. The index shows the latest marks; lessons.md keeps them all.
    """
    code = normalize_lang(lang)
    active = sorted((l for l in lessons if l.status == "active"), key=lambda x: x.id)
    lines = [text_for(INDEX_TEXT, code, "progress")]
    if not active:
        lines.append(text_for(INDEX_TEXT, code, "no_progress"))
        return "\n".join(lines)
    returned, applied, untested = [], [], []
    for l in active:
        state = progress_state(l)[0]
        if state == "returned":
            returned.append(l)
        elif state == "applied":
            applied.append(l)
        else:
            untested.append(l)
    returned.sort(key=lambda l: (progress_state(l)[1], l.id), reverse=True)
    applied.sort(key=lambda l: (progress_state(l)[1], l.id), reverse=True)
    if returned:
        lines.append(text_for(INDEX_TEXT, code, "returned_label"))
        for l in returned[:MAX_PROGRESS_ROWS]:
            _, date, evidence = progress_state(l)
            lines.append(
                text_for(
                    INDEX_TEXT,
                    code,
                    "returned_line",
                    id=l.id,
                    date=date,
                    evidence=_clip(evidence, MAX_PROGRESS_EVIDENCE),
                )
            )
    if applied:
        lines.append(text_for(INDEX_TEXT, code, "applied_label"))
        for l in applied[:MAX_PROGRESS_ROWS]:
            lines.append(
                text_for(
                    INDEX_TEXT,
                    code,
                    "applied_line",
                    id=l.id,
                    dates=", ".join(_applied_dates(l)),
                )
            )
    if untested:
        lines.append(text_for(INDEX_TEXT, code, "untested_label"))
        lines.append("- " + ", ".join(l.id for l in untested))
    return "\n".join(lines)


def report_lines(wiki_dir, lang="en"):
    reports_dir = os.path.join(wiki_dir, "reports")
    names = []
    if os.path.isdir(reports_dir):
        names = sorted(
            n for n in os.listdir(reports_dir)
            if n.endswith(".md") and not n.startswith(".")
        )
    lines = [text_for(INDEX_TEXT, lang, "reports"), ""]
    if not names:
        lines.append(text_for(INDEX_TEXT, lang, "no_reports"))
        return "\n".join(lines)
    shown = names[-MAX_INDEX_REPORTS:]
    for name in shown:
        lines.append(f"- [{name[:-3]}](reports/{name})")
    if len(names) > len(shown):
        lines.append(
            text_for(INDEX_TEXT, lang, "reports_more", shown=len(shown), total=len(names))
        )
    return "\n".join(lines)


def render_index(lessons, wiki_dir, lang="en"):
    code = normalize_lang(lang)
    intro = text_for(INDEX_TEXT, code, "intro")
    body = (
        f"# {text_for(INDEX_TEXT, code, 'title')}\n\n"
        f"{intro}\n\n"
        f"{PROGRESS_START}\n{progress_lines(lessons, code)}\n{PROGRESS_END}\n\n"
        f"{MARKER_START}\n{lesson_lines(lessons, code, wiki_dir)}\n{MARKER_END}\n\n"
        f"{REPORTS_START}\n{report_lines(wiki_dir, code)}\n{REPORTS_END}\n"
    )
    return body


def prepare_index(wiki_dir, lessons, lang="en"):
    """Return the updated index text, or None when there is no index or no markers.

    Raises UnreadableFile when index.md exists but cannot be read, so callers abort before
    writing anything else. An index from 0.2 without progress markers stays valid: the
    progress block is inserted right before the lessons block on the next write.
    """
    index_path = os.path.join(wiki_dir, "index.md")
    existing = read_text(index_path)
    if existing is None:
        return None
    if MARKER_START not in existing or MARKER_END not in existing:
        return None
    code = normalize_lang(lang)
    lesson_block = f"{MARKER_START}\n{lesson_lines(lessons, code, wiki_dir)}\n{MARKER_END}"
    new = re.sub(
        re.escape(MARKER_START) + r".*?" + re.escape(MARKER_END),
        lambda _: lesson_block,
        existing,
        flags=re.S,
    )
    progress_block = f"{PROGRESS_START}\n{progress_lines(lessons, code)}\n{PROGRESS_END}"
    if PROGRESS_START in new and PROGRESS_END in new:
        new = re.sub(
            re.escape(PROGRESS_START) + r".*?" + re.escape(PROGRESS_END),
            lambda _: progress_block,
            new,
            flags=re.S,
        )
    else:
        new = new.replace(MARKER_START, progress_block + "\n\n" + MARKER_START, 1)
    report_block = f"{REPORTS_START}\n{report_lines(wiki_dir, code)}\n{REPORTS_END}"
    if REPORTS_START in new and REPORTS_END in new:
        new = re.sub(
            re.escape(REPORTS_START) + r".*?" + re.escape(REPORTS_END),
            lambda _: report_block,
            new,
            flags=re.S,
        )
    return new


def prepare_reports_index(wiki_dir, lang="en"):
    index_path = os.path.join(wiki_dir, "index.md")
    existing = read_text(index_path)
    if existing is None:
        return None
    if REPORTS_START not in existing or REPORTS_END not in existing:
        return None
    code = normalize_lang(lang)
    report_block = f"{REPORTS_START}\n{report_lines(wiki_dir, code)}\n{REPORTS_END}"
    return re.sub(
        re.escape(REPORTS_START) + r".*?" + re.escape(REPORTS_END),
        lambda _: report_block,
        existing,
        flags=re.S,
    )
