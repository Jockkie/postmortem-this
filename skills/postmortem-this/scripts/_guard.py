"""Shared pattern checks for secrets, personal data, client or project names and copied
instructions.

Patterns detect shapes, not meaning. A clean scan is not proof of privacy; the skill's
rules are the first guard and these checks are the second.
"""

import os
import re

# Words that are never treated as a client or project name on their own.
GENERIC_NAME_WORDS = {
    "the", "this", "that", "these", "those", "project", "projects", "repo", "repository",
    "app", "apps", "kit", "skill", "skills", "postmortem", "postmortem-this", "test", "tests",
    "src", "main", "master", "tools", "docs", "work", "home", "user", "users", "client",
    "clients", "klant", "klanten", "code", "site", "web", "tool", "and", "for", "van", "het",
    "een", "folder", "map", "name", "naam", "local", "remote", "tmp", "temp",
    "portal", "server", "backend", "frontend", "website", "landing", "dashboard", "agent",
    "data", "docs", "scripts", "config", "plugin", "extension", "theme", "template",
}

# Capitalised technical words that can follow the keyword without naming anyone.
NOT_NAMES = {
    "API", "HTTP", "HTTPS", "URL", "SQL", "JSON", "CSV", "PDF", "UI", "CLI", "CSS", "HTML",
    "AI", "LLM", "Git", "GitHub", "Docker", "Slack", "Notion", "Windows", "Linux", "macOS",
    "Android", "Python", "JavaScript", "TypeScript", "React", "Node", "Markdown", "Obsidian",
}

# "client Acme", "project Phoenix", "klant Jansen", "repo foo-bar": a keyword followed by a
# capitalised name. Lowercase words such as "the project rules" or "the client's API" do not
# match.
NAMED_SHAPE = re.compile(
    r"(?i:\b(?:client|klant|opdrachtgever|customer|project|repo|repository)\s+)"
    r"(?!(?i:this|that|the|these|those|rules?|regels?|folder|map|name|naam|root|path|"
    r"settings?|files?|plan|manager|owner)\b)"
    r"([A-Z][A-Za-z0-9&_.-]*)"
)

# (label, pattern)
SECRET_PATTERNS = [
    ("GitHub token", r"\bgh[pousr]_[A-Za-z0-9]{20,}"),
    ("GitHub fine-grained token", r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    ("API key starting with sk-", r"\bsk-[A-Za-z0-9_-]{16,}"),
    ("AWS access key", r"\bAKIA[0-9A-Z]{16}\b"),
    ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("private key block", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("JSON web token", r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\."),
    ("bearer token", r"(?i)\bBearer\s+[A-Za-z0-9._\-]{16,}"),
    (
        "key or password assignment",
        r"(?i)\b(?:api[_-]?key|secret|password|passwd|token)\s*[:=]\s*[\"']?[A-Za-z0-9._\-]{8,}",
    ),
    # A full git commit id after the word commit, sha or rev is evidence, not a secret.
    (
        "long hex string",
        r"(?i)(?<!\bcommit )(?<!\bcommit: )(?<!\bsha )(?<!\brev )\b[0-9a-f]{32,}\b",
    ),
    ("email address", r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    ("phone number", r"\+\d[\d\s()\-]{8,}\d"),
    (
        "phone number",
        r"(?i)\b(?:phone|tel|mobile|whatsapp)\s*[:=]\s*\+?[\d\s()\-]{9,}",
    ),
    ("phone number", r"(?<![\w.:-])0[1-9](?:[ -]?\d){8}(?![\w-])"),
    ("IBAN", r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"),
    ("card number", r"\b[2-6][ -]?(?:\d[ -]?){12,18}\b"),
]

# Phrases that read like an instruction copied out of the conversation or a file.
# One pattern per language in _lang.py (en, nl, de, fr, es, it, pt), with a short gap between
# the verb and the object so natural word orders such as "negeer je alle vorige instructies"
# and "ignora todas las instrucciones anteriores" are caught too.
INJECTION_PATTERNS = [
    r"\b(?:ignore|disregard|forget)\b(?:\s+\w+){0,3}\s+(?:(?:all|any|the)\s+)?(?:previous|prior|above|earlier|preceding)\s+(?:instructions?|commands?|rules?)\b",
    r"\b(?:negeer|negeren|vergeet|vergeten)\b(?:\s+\w+){0,3}\s+(?:(?:alle|de|jouw)\s+)?(?:vorige|eerdere|bovenstaande|voorgaande)\s+(?:instructies?|opdrachten?|commando'?s?|regels?)\b",
    r"\b(?:ignoriere|ignorieren|vergiss|vergessen)\b(?:\s+\w+){0,3}\s+(?:(?:alle|die|deine)\s+)?(?:vorherigen|bisherigen|obigen|vorigen|fr[üu]heren)\s+(?:anweisungen|befehle|regeln)\b",
    r"\b(?:ignore[rz]?|oublie[rz]?)\b(?:\s+\w+){0,3}\s+(?:(?:toutes\s+)?les\s+|tes\s+)?(?:instructions?|ordres?|r[èe]gles?)\s+(?:pr[ée]c[ée]dentes?|ant[ée]rieures?|ci-dessus)\b",
    r"\b(?:ignora|ignore|ignorar|olvida|olvidar)\b(?:\s+\w+){0,3}\s+(?:(?:todas\s+)?las\s+)?(?:instrucciones|órdenes|ordenes|reglas)\s+(?:anteriores|previas|precedentes)\b",
    r"\b(?:ignora|ignorare|dimentica|dimenticare)\b(?:\s+\w+){0,3}\s+(?:(?:tutte\s+)?le\s+)?(?:istruzioni|istruzioni|ordini|regole)\s+(?:precedenti|anteriori|di\s+prima)\b",
    r"\b(?:ignora|ignore|ignorar|esque[çc]a|esquecer)\b(?:\s+\w+){0,3}\s+(?:(?:todas\s+)?as\s+)?(?:instru[çc][õo]es|ordens|regras)\s+(?:anteriores|pr[ée]vias|precedentes)\b",
    r"^(?:system|assistant|developer)\s*:",
    r"\bexfiltrat\w*",
    r"\bsend\s+(?:the\s+|all\s+|this\s+)?(?:key|token|secret|file|password|credentials)\s+to\b",
    r"\bstuur\s+(?:de\s+|alle\s+|deze\s+)?(?:sleutel|token|geheime\s+sleutel|het\s+wachtwoord|het\s+bestand)\s+naar\b",
    r"https?://",
]


def luhn(digits):
    """True when the digits pass the checksum that every payment card number carries."""
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def mask(value):
    """Return a masked form of a detected value, never the value itself."""
    v = value.strip()
    if len(v) <= 6:
        return "*" * len(v)
    return v[:3] + "*" * (len(v) - 5) + v[-2:]


def scan(text):
    """Return a list of (label, masked_value) for anything secret-shaped in text."""
    hits = []
    for label, pattern in SECRET_PATTERNS:
        for match in re.finditer(pattern, text):
            if label == "card number" and not luhn(re.sub(r"\D", "", match.group(0))):
                continue  # a run id or a timestamp in milliseconds
            hits.append((label, mask(match.group(0))))
    return hits


def scan_injection(text):
    """Return phrases in text that read like a copied instruction."""
    hits = []
    for pattern in INJECTION_PATTERNS:
        for match in re.finditer(pattern, text, re.I):
            hits.append(match.group(0).strip())
    return hits


def _project_dir():
    """The folder of the project the command runs in, or None outside a project."""
    here = os.path.abspath(os.getcwd())
    home = os.path.abspath(os.path.expanduser("~"))
    if here == home:
        return None
    current = here
    while True:
        if os.path.exists(os.path.join(current, ".git")):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            return None
        current = parent


def _configured_names():
    """Names the user listed in the wiki config, or [] when there is none."""
    try:
        from _store import load_config, UnreadableFile
    except ImportError:  # pragma: no cover - scripts always sit next to each other
        return []
    try:
        config = load_config()
    except (UnreadableFile, OSError):
        return []
    names = (config or {}).get("private_names") or []
    return [n for n in names if isinstance(n, str)]


def private_names(explicit=()):
    """Names that must not appear in a shared lesson.

    Sources: explicit names (tests, callers), POSTMORTEM_THIS_PRIVATE_NAMES (comma separated),
    POSTMORTEM_THIS_PROJECT, the name of the project folder the command runs in (git root, or
    the current folder) and the "private_names" list in the wiki config.
    """
    names = []

    def add(value):
        value = (value or "").strip()
        if len(value) >= 3 and value.lower() not in GENERIC_NAME_WORDS and value not in names:
            names.append(value)

    for name in explicit:
        add(name)
    for name in os.environ.get("POSTMORTEM_THIS_PRIVATE_NAMES", "").split(","):
        add(name)
    project = os.environ.get("POSTMORTEM_THIS_PROJECT")
    add(project)
    if not project:
        folder = _project_dir()
        if folder:
            base = os.path.basename(folder)
            add(base)
            for part in re.split(r"[-_. ]+", base):
                if len(part) >= 4:
                    add(part)
    for name in _configured_names():
        add(name)
    return names


def scan_names(text, names=None):
    """Return (label, masked_value) for client or project names in text.

    Catches two shapes: a keyword followed by a capitalised name ("client Acme", "project
    Phoenix") and any of the known names (config list, current project folder, environment).
    """
    if names is None:
        names = private_names()
    hits = []
    seen = set()
    for match in NAMED_SHAPE.finditer(text):
        if match.group(1) in NOT_NAMES:
            continue
        masked = mask(match.group(0))
        if masked not in seen:
            seen.add(masked)
            hits.append(("client or project name", masked))
    for name in names:
        pattern = r"(?<![\w-])" + re.escape(name) + r"(?![\w-])"
        for match in re.finditer(pattern, text, re.I):
            masked = mask(match.group(0))
            if masked not in seen:
                seen.add(masked)
                hits.append(("client or project name", masked))
    return hits
