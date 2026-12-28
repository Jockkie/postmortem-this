#!/usr/bin/env python3
"""Check every SKILL.md in skills/: frontmatter parsed as YAML, name, description,
referenced files, no em dashes.

The frontmatter is parsed with a real YAML parser, not with a regex: an unquoted colon
followed by a space inside the description makes the whole file invalid for a strict reader
even when a lenient one shows the skill anyway.
"""
import glob
import os
import re
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_frontmatter(text):
    """Return (mapping, error) for a SKILL.md text with a --- block at the top."""
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None, "no frontmatter"
    try:
        front = yaml.safe_load(m.group(1))
    except yaml.YAMLError as e:
        return None, f"frontmatter is not valid YAML: {e}"
    if not isinstance(front, dict):
        return None, "frontmatter is not a mapping"
    return front, None


def check(skills_root=None):
    root = skills_root or ROOT
    errors = []
    skills = glob.glob(os.path.join(root, "skills", "*", "SKILL.md"))
    if not skills:
        errors.append("no skills/<name>/SKILL.md found")
    for skill_md in skills:
        folder = os.path.dirname(skill_md)
        with open(skill_md, encoding="utf-8") as handle:
            text = handle.read()
        front, error = load_frontmatter(text)
        if error:
            errors.append(f"{skill_md}: {error}")
            continue
        name = front.get("name")
        desc = front.get("description")
        if name != os.path.basename(folder):
            errors.append(f"{skill_md}: name must match the folder name")
        if not isinstance(desc, str) or not desc.strip():
            errors.append(f"{skill_md}: description missing or not a string")
        elif len(desc) > 1024:
            errors.append(f"{skill_md}: description longer than 1024 characters")
        for md in glob.glob(os.path.join(folder, "**", "*.md"), recursive=True):
            with open(md, encoding="utf-8") as handle:
                body = handle.read()
            for ref in set(re.findall(r"`((?:references|templates|scripts)/[\w\-.]+)`", body)):
                if not os.path.exists(os.path.join(folder, ref)):
                    errors.append(f"{md}: names {ref}, which does not exist")
            if "\u2014" in body:
                errors.append(f"{md}: contains an em dash")
    return errors


def main():
    errors = check()
    for e in errors:
        print(e)
    print(f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
