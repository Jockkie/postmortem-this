#!/usr/bin/env python3
"""Offer the postmortem-this pointer or automatic loader, after consent.

    python3 scripts/install_pointer.py --harness claude      # preview, changes nothing, exit 2
    python3 scripts/install_pointer.py --harness claude --yes
    python3 scripts/install_pointer.py --file ~/AGENTS.md --yes
    python3 scripts/install_pointer.py --dir some-project --yes

    python3 scripts/install_pointer.py --harness claude --auto-load --yes
    python3 scripts/install_pointer.py --dir some-project --harness claude --auto-load --yes   # project .claude/settings.json
    python3 scripts/install_pointer.py --harness hermes --auto-load --yes

The pointer is a block in a harness's general instruction file. It tells the next run, of
any harness on this computer, to read the shared postmortem-this wiki index before starting
a new project or a big task, to pick only the lessons that match and say in one short line
what it does differently, and to offer a postmortem at most once per task.

--auto-load installs the session-start hook instead, so the index is in context without
relying on the model opening it. It copies scripts/session_hook.py to the shared
~/.postmortem-this/hooks/ folder and registers it after consent:

- claude: a SessionStart hook in ~/.claude/settings.json (or .claude/settings.json in a
  project with --dir), per https://code.claude.com/docs/en/hooks
- hermes: a pre_llm_call shell hook in $HERMES_HOME/config.yaml (first turn only), per
  https://hermesagent.com/docs/user-guide/features/hooks. Hermes runs a new hook only
  after approving it in $HERMES_HOME/shell-hooks-allowlist.json; the installer reports
  that status and the step (hermes hooks list, the TTY prompt or --accept-hooks) but
  never writes the allowlist itself.

The wiki path comes from ~/.postmortem-this/config.json, so the same pointer or hook works
for every project. Without --yes nothing is changed; the exact change is printed. Running
twice changes nothing the second time.
"""

import argparse
import json
import os
import re
import shlex
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lang import POINTER_TEXT, normalize_lang
from _store import (
    UnreadableFile,
    atomic_write,
    config_home,
    config_path,
    ensure_writable,
    load_config,
    read_text,
)

MARKER = "## postmortem-this"
HOOK_SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session_hook.py")
HOOK_NAME = "postmortem-this-index.py"
AUTO_LOAD_HARNESSES = ("claude", "hermes")

HARNESS_TARGETS = {
    "claude": "~/.claude/CLAUDE.md",
    "codex": "~/.codex/AGENTS.md",
    "hermes": "~/.hermes/SOUL.md",
    "opencode": "~/.config/opencode/AGENTS.md",
    "agents": "~/AGENTS.md",
}


def harness_target(harness):
    pattern = HARNESS_TARGETS[harness]
    if harness == "hermes" and os.environ.get("HERMES_HOME"):
        pattern = os.path.join(os.environ["HERMES_HOME"], "SOUL.md")
    if harness == "claude" and os.environ.get("CLAUDE_CONFIG_DIR"):
        pattern = os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "CLAUDE.md")
    return os.path.expanduser(pattern)


def hook_script_path():
    return os.path.join(config_home(), "hooks", HOOK_NAME)


def claude_settings_path(project_dir=None):
    if project_dir:
        return os.path.join(os.path.abspath(project_dir), ".claude", "settings.json")
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    return os.path.join(base, "settings.json")


def hermes_config_path():
    home = os.environ.get("HERMES_HOME") or os.path.expanduser("~/.hermes")
    return os.path.join(home, "config.yaml")


def hermes_allowlist_path():
    """Hermes' own shell-hook consent list, next to config.yaml."""
    return os.path.join(os.path.dirname(hermes_config_path()), "shell-hooks-allowlist.json")


def hermes_allowlist_state(command):
    """Return (state, approved_at) for our hook in Hermes' allowlist.

    State is "allowed", "not allowlisted" or "unreadable". This script only reads the
    file; approval is Hermes' step (TTY prompt, --accept-hooks or HERMES_ACCEPT_HOOKS).
    """
    try:
        with open(hermes_allowlist_path(), encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        return "not allowlisted", None
    except (OSError, ValueError, UnicodeDecodeError):
        return "unreadable", None
    approvals = data.get("approvals") if isinstance(data, dict) else None
    if not isinstance(approvals, list):
        return "unreadable", None
    for entry in approvals:
        if (isinstance(entry, dict) and entry.get("event") == "pre_llm_call"
                and entry.get("command") == command):
            return "allowed", entry.get("approved_at")
    return "not allowlisted", None


def hermes_allowlist_note(command):
    """One status line plus the step Hermes still needs, for the installer output."""
    path = hermes_allowlist_path()
    state, approved_at = hermes_allowlist_state(command)
    if state == "allowed":
        when = f" (approved {approved_at})" if approved_at else ""
        return f"  allowlist: allowed in {path}{when}"
    if state == "unreadable":
        return (
            f"  allowlist: could not read {path}. Hermes will not run the hook until it is "
            "approved: check `hermes hooks list`, then approve at the prompt or start Hermes "
            "once with --accept-hooks."
        )
    return (
        f"  allowlist: not allowlisted yet in {path}. Hermes will not run the hook at runtime "
        "until you approve it: run `hermes hooks list` (it shows \"not allowlisted\") and "
        "approve at the prompt on the next run, or start Hermes once with --accept-hooks "
        "(or HERMES_ACCEPT_HOOKS=1). This script does not write the allowlist."
    )


def hook_command(index_path, lang="en"):
    return " ".join(
        shlex.quote(part)
        for part in (sys.executable, hook_script_path(), os.path.abspath(index_path), lang)
    )


def hermes_yaml_block(command):
    return (
        "hooks:\n"
        "  pre_llm_call:\n"
        f"    - command: {json.dumps(command)}\n"
        "      timeout: 15\n"
    )


def apply_hermes_hook(text, command):
    """Return (new_text, changed). Adds one pre_llm_call entry for our hook to config.yaml.

    Only edits the text around the hooks block; other keys and comments stay as they are.
    """
    lines = text.splitlines()
    if any(HOOK_NAME in line for line in lines):
        return text, False
    hooks_index = None
    for i, line in enumerate(lines):
        if re.match(r"^hooks:\s*(\{\s*\}\s*)?(#.*)?$", line):
            hooks_index = i
            break
    if hooks_index is None:
        body = text.rstrip("\n")
        block = hermes_yaml_block(command)
        new = (body + "\n\n" + block) if body else block
        return new, True

    if lines[hooks_index].strip() != "hooks:":
        lines[hooks_index] = "hooks:"
    # End of the top-level hooks block: next non-blank line with no indentation.
    block_end = len(lines)
    for j in range(hooks_index + 1, len(lines)):
        line = lines[j]
        if line.strip() and not line[0].isspace() and not line.lstrip().startswith("#"):
            block_end = j
            break

    pre_index = None
    pre_indent = None
    for j in range(hooks_index + 1, block_end):
        match = re.match(r"^(\s+)pre_llm_call:\s*$", lines[j])
        if match:
            pre_index = j
            pre_indent = match.group(1)
            break
    if pre_index is None:
        insert = [
            "  pre_llm_call:",
            f"    - command: {json.dumps(command)}",
            "      timeout: 15",
        ]
        lines[hooks_index + 1:hooks_index + 1] = insert
        return "\n".join(lines) + "\n", True

    item_indent = pre_indent + "  "
    sub_end = pre_index + 1
    while sub_end < block_end:
        line = lines[sub_end]
        if line.strip() and not line.lstrip().startswith("#"):
            indent = len(line) - len(line.lstrip())
            if indent <= len(pre_indent):
                break
        sub_end += 1
    lines[sub_end:sub_end] = [
        f"{item_indent}- command: {json.dumps(command)}",
        f"{item_indent}  timeout: 15",
    ]
    return "\n".join(lines) + "\n", True


def apply_claude_hook(settings_text, command):
    """Return (json_text, changed). Raises ValueError when the existing JSON is not usable."""
    data = json.loads(settings_text) if settings_text.strip() else {}
    if not isinstance(data, dict):
        raise ValueError("settings.json does not hold a JSON object")
    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError("settings.json has a non-object 'hooks' key")
    sessions = hooks.setdefault("SessionStart", [])
    if not isinstance(sessions, list):
        raise ValueError("settings.json has a non-list 'hooks.SessionStart' key")
    for group in sessions:
        if not isinstance(group, dict):
            continue
        entries = group.get("hooks")
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if isinstance(entry, dict) and HOOK_NAME in str(entry.get("command", "")):
                if entry.get("command") == command:
                    return settings_text, False
                entry["command"] = command
                entry["timeout"] = entry.get("timeout", 15)
                return json.dumps(data, indent=2, ensure_ascii=False) + "\n", True
    sessions.append({"hooks": [{"type": "command", "command": command, "timeout": 15}]})
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n", True


def block_text(index_path, lang="en"):
    body = POINTER_TEXT[normalize_lang(lang)].format(index=index_path)
    return f"{MARKER}\n\n{body}\n"


def choose_project_target(explicit, folder):
    if explicit:
        return explicit if os.path.isabs(explicit) else os.path.join(folder, explicit)
    for name in ("AGENTS.md", "CLAUDE.md"):
        path = os.path.join(folder, name)
        if os.path.exists(path):
            return path
    return os.path.join(folder, "AGENTS.md")


def has_pointer(text):
    return MARKER in text


def write_pointer(target, text):
    """Write the target file, or report plainly that nothing was changed."""
    try:
        ensure_writable(os.path.dirname(os.path.abspath(target)), [target])
        atomic_write(target, text)
    except OSError as e:
        print(f"error: could not write {target}: {e}; nothing was changed")
        return False
    return True


def replace_or_append(existing, block):
    """Replace an existing postmortem-this section, or append the block to the file."""
    if MARKER in existing:
        pattern = re.compile(r"^" + re.escape(MARKER) + r".*?(?=\n## |\Z)", re.S | re.M)
        replaced = pattern.sub(lambda _: block.rstrip("\n"), existing, count=1)
        return replaced.rstrip("\n") + "\n"
    if not existing.strip():
        return "# Agent instructions\n\n" + block
    return existing.rstrip("\n") + "\n\n" + block


def install_auto_load(args, index_path, lang):
    harness = args.harness
    if not harness:
        print("error: --auto-load needs --harness claude or --harness hermes")
        return 2
    if harness not in AUTO_LOAD_HARNESSES:
        print(
            f"error: no automatic loader is documented for {harness}; "
            "use the instruction-file pointer (omit --auto-load) or pass --harness "
            + " or --harness ".join(AUTO_LOAD_HARNESSES)
        )
        return 2
    if harness == "hermes" and args.dir:
        print(
            "error: Hermes shell hooks live in $HERMES_HOME/config.yaml, not in a project; "
            "use --harness hermes without --dir"
        )
        return 2
    if harness == "hermes" and args.file:
        print("error: Hermes shell hooks live in $HERMES_HOME/config.yaml; drop --file")
        return 2
    if harness == "claude" and args.file:
        print("error: Claude Code hooks live in settings.json; use --dir or --harness claude")
        return 2

    command = hook_command(index_path, lang)
    script = hook_script_path()
    if harness == "claude":
        target = claude_settings_path(args.dir)
        label = "settings.json"
        snippet = json.dumps(
            {"hooks": {"SessionStart": [{"hooks": [
                {"type": "command", "command": command, "timeout": 15}
            ]}]}},
            indent=2,
        )
    else:
        target = hermes_config_path()
        label = "config.yaml"
        snippet = hermes_yaml_block(command)
    try:
        existing = read_text(target)
    except UnreadableFile as e:
        print(f"error: {e}")
        return 7
    existing_text = existing or ""

    try:
        if harness == "claude":
            wanted, changed = apply_claude_hook(existing_text, command)
        else:
            wanted, changed = apply_hermes_hook(existing_text, command)
    except ValueError as e:
        print(f"error: {target}: {e}; left unchanged")
        return 7

    if not changed:
        if not os.path.exists(script):
            if not args.yes:
                print(f"hook script missing at {script}; consent required to write it.")
                return 2
            os.makedirs(os.path.dirname(script), exist_ok=True)
            shutil.copyfile(HOOK_SOURCE, script)
            os.chmod(script, 0o755)
            print(f"wrote hook script {script}")
        print(f"auto-load hook already present in {target}")
        if harness == "hermes":
            print(hermes_allowlist_note(command))
        return 0

    if not args.yes:
        print(f"consent required before changing {target}.")
        print("Ask the user one yes/no question, then rerun with --yes. Nothing was changed.")
        print(f"The hook script will be copied to: {script}")
        print(f"and the {label} entry will be:")
        print()
        print(snippet)
        if harness == "hermes":
            print(
                "Hermes runs the hook only after you approve it: `hermes hooks list` shows "
                "the status (\"not allowlisted\" until then), and you approve at the prompt "
                "or start Hermes once with --accept-hooks."
            )
        return 2

    try:
        os.makedirs(os.path.dirname(script), exist_ok=True)
        shutil.copyfile(HOOK_SOURCE, script)
        os.chmod(script, 0o755)
        atomic_write(target, wanted)
    except OSError as e:
        print(f"error: could not install the auto-load hook: {e}")
        return 7
    print(f"installed the session-start hook in {target} ({label})")
    print(f"  hook script: {script}")
    print(f"  index: {os.path.abspath(index_path)}")
    if harness == "hermes":
        print(hermes_allowlist_note(command))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Add the postmortem-this pointer block.")
    p.add_argument("--yes", action="store_true", help="the user agreed to the change")
    p.add_argument("--harness", choices=sorted(HARNESS_TARGETS), default=None)
    p.add_argument("--file", default=None, help="explicit instruction file to change")
    p.add_argument("--dir", default=None, help="project folder: target its AGENTS.md or CLAUDE.md")
    p.add_argument("--language", default=None, help="language of the pointer text")
    p.add_argument("--index", default=None, help="wiki index path (default: from the config)")
    p.add_argument(
        "--auto-load",
        action="store_true",
        help="install the session-start hook (claude, hermes) so the index loads automatically",
    )
    args = p.parse_args(argv)

    try:
        config = load_config()
    except UnreadableFile as e:
        print(f"error: {e}")
        return 7
    index_path = args.index
    if not index_path:
        if not config or not config.get("wiki"):
            print(f"error: no wiki configured (looked for {config_path()}); set it up with "
                  "wiki.py init first, after the user agrees")
            return 7
        index_path = os.path.join(config["wiki"], "index.md")
    lang = normalize_lang(args.language or (config or {}).get("language", "en"))

    if args.auto_load:
        return install_auto_load(args, index_path, lang)

    if args.file or args.dir:
        target = choose_project_target(args.file, args.dir or ".")
    elif args.harness:
        target = harness_target(args.harness)
    else:
        print("error: say which harness gets the pointer: --harness "
              + ", ".join(sorted(HARNESS_TARGETS))
              + ", or pass --file PATH or --dir PROJECT")
        print(f"Harness instruction files: " + ", ".join(
            f"{name}={HARNESS_TARGETS[name]}" for name in sorted(HARNESS_TARGETS)))
        return 2

    block = block_text(index_path, lang)

    try:
        existing = read_text(target)
    except UnreadableFile as e:
        print(f"error: {e}")
        return 7
    existing_text = existing or ""
    if has_pointer(existing_text):
        wanted = replace_or_append(existing_text, block)
        if wanted.strip() == existing_text.strip():
            print(f"pointer already present in {target}")
            return 0
        if not args.yes:
            print(f"{target} has an older postmortem-this pointer. Consent required before changing it.")
            print("Ask the user, then rerun with --yes. Nothing was changed.")
            print("The block it would become:")
            print()
            print(block)
            return 2
        if not write_pointer(target, wanted):
            return 7
        print(f"updated the pointer in {target}")
        return 0

    if not args.yes:
        print(f"consent required before changing {target}.")
        print("Ask the user one yes/no question, then rerun with --yes. Nothing was changed.")
        print("The block to add:")
        print()
        print(block)
        return 2

    if not write_pointer(target, replace_or_append(existing_text, block)):
        return 7
    print(f"added the pointer to {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
