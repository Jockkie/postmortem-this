import os
import re
import unittest

from _load import ROOT

SKIP_DIRS = {".git", "dist", "__pycache__", ".pytest_cache"}
TEXT_EXT = {
    ".md", ".txt", ".py", ".sh", ".json", ".yml", ".yaml", ".toml", ".cfg", ".ini", "",
}
HOME_PLACEHOLDERS = {"you", "user", "me", "example", "name"}
HOME_PATH = re.compile(r"(?<![\w.-])/(?:Users|home)/([A-Za-z0-9._-]+)")
WINDOWS_HOME = re.compile(r"[A-Za-z]:\\Users\\([A-Za-z0-9._-]+)")

# Structural strings that must not ship with the kit. They are assembled from two parts so
# this file does not match its own scan: the test scans itself like every other file.
STRUCTURAL = [
    '"slash_' + 'commands"',
    '"mcp_' + 'servers"',
    '"permissionMode":' + '"bypassPermissions"',
]
# Neutral samples, used to prove the scanner works. They appear nowhere in the repo.
SAMPLES = ["neutral-private-workspace", "neutral-private-skill"]
ENV_VAR = "POSTMORTEM_THIS_PRIVATE_NAMES"


def external_names(environ=None):
    """Private names supplied from outside the repo, comma or newline separated.

    The real names of the person running the scan never sit in this repository. Set
    POSTMORTEM_THIS_PRIVATE_NAMES to the words that must not appear and this test scans for
    them as well. Unset, the scan still covers the structural strings, home paths, account
    names in saved results and raw logs.
    """
    raw = (environ if environ is not None else os.environ).get(ENV_VAR, "")
    return [part.strip() for part in re.split(r"[,\n]", raw) if part.strip()]


def needles(environ=None):
    return STRUCTURAL + external_names(environ)


def find_hits(files, names):
    """Return one line per (relative path, text) pair that contains any of names."""
    hits = []
    for rel, text in files:
        for needle in names:
            if needle in text:
                hits.append(f"{rel}: contains {needle!r}")
    return hits


def iter_text_files():
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            path = os.path.join(base, name)
            ext = os.path.splitext(name)[1]
            if ext not in TEXT_EXT and name not in ("LICENSE",):
                continue
            try:
                with open(path, encoding="utf-8") as fh:
                    yield path, fh.read()
            except (UnicodeDecodeError, OSError):
                continue


def repo_files():
    return [(os.path.relpath(path, ROOT), text) for path, text in iter_text_files()]


class PrivacyTest(unittest.TestCase):
    def test_no_machine_home_paths_in_repo(self):
        hits = []
        for path, text in iter_text_files():
            rel = os.path.relpath(path, ROOT)
            for i, line in enumerate(text.splitlines(), 1):
                if any(
                    m.group(1) not in HOME_PLACEHOLDERS
                    for m in list(HOME_PATH.finditer(line)) + list(WINDOWS_HOME.finditer(line))
                ):
                    hits.append(f"{rel}:{i}: {line.strip()[:120]}")
        self.assertEqual(hits, [], "absolute home paths in repo:\n" + "\n".join(hits))

    def test_no_personal_environment_or_raw_harness_logs(self):
        files = repo_files()
        scanned = {path for path, _ in files}
        self.assertIn(os.path.relpath(os.path.abspath(__file__), ROOT), scanned,
                      "this test scans itself too")
        hits = find_hits(files, needles())
        self.assertEqual(hits, [], "\n".join(hits))

    def test_scanner_catches_a_private_name(self):
        text = "The notes of the neutral-private-workspace project."
        hits = find_hits([("sample.md", text)], needles({"POSTMORTEM_THIS_PRIVATE_NAMES": ""}) + SAMPLES)
        self.assertEqual(len(hits), 1, hits)
        self.assertIn("neutral-private-workspace", hits[0])
        self.assertEqual(find_hits([("sample.md", text)], STRUCTURAL), [])

    def test_external_names_come_from_the_environment(self):
        self.assertEqual(external_names({}), [])
        self.assertEqual(
            external_names({ENV_VAR: "alpha-name, beta-name\n gamma-name ,"}),
            ["alpha-name", "beta-name", "gamma-name"],
        )
        previous = os.environ.get(ENV_VAR)
        os.environ[ENV_VAR] = "neutral-private-skill"
        try:
            self.assertIn("neutral-private-skill", needles())
        finally:
            if previous is None:
                os.environ.pop(ENV_VAR, None)
            else:
                os.environ[ENV_VAR] = previous
        self.assertNotIn("neutral-private-skill", needles({"POSTMORTEM_THIS_PRIVATE_NAMES": ""}))

    def test_no_raw_transcripts_in_evals_results(self):
        results = os.path.join(ROOT, "evals", "results")
        raw = []
        for base, _dirs, files in os.walk(results):
            for name in files:
                if name.endswith(".jsonl"):
                    raw.append(os.path.relpath(os.path.join(base, name), ROOT))
        self.assertEqual(raw, [], "raw harness transcripts belong outside the repo")

    def test_saved_results_do_not_carry_real_account_names(self):
        leaks = []
        for path, text in iter_text_files():
            rel = os.path.relpath(path, ROOT)
            if not rel.startswith("evals" + os.sep + "results"):
                continue
            for line in text.splitlines():
                if re.search(r"\b(?:jockkie|jock)\b", line, re.I) and "info@jockkie.com" not in line:
                    if "jockkie.com" in line.lower() or "Jockkie Studio" in line:
                        continue
                    leaks.append(f"{rel}: {line.strip()[:120]}")
        self.assertEqual(leaks, [], "\n".join(leaks))


if __name__ == "__main__":
    unittest.main()
