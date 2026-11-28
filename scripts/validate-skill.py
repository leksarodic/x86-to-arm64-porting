#!/usr/bin/env python3
"""Validate the skill package.

Dependency-free so it runs in CI and on a bare machine. Checks:

  * SKILL.md frontmatter declares `name` and `description`
  * the frontmatter `name` matches the skill directory name
  * an H1 heading and a body follow the frontmatter
  * every references/*.md file is linked from SKILL.md, and every linked
    reference exists
  * every relative file link in README.md resolves
  * no local absolute paths leaked into the instructions
  * SKILL.md stays inside a size budget so it stays loadable

Exit code is 0 when clean, 1 when any check fails.
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "SKILL.md")
README = os.path.join(ROOT, "README.md")
REFS_DIR = os.path.join(ROOT, "references")

MAX_SKILL_LINES = 400
MAX_DESCRIPTION = 1024
MIN_DESCRIPTION = 40

# Absolute paths that indicate a machine-specific leak. The skill legitimately
# mentions /opt/homebrew, /proc, /usr/local as *target* facts, so only the
# home-directory and user-profile forms are treated as failures.
LEAK_PATTERNS = [
    (re.compile(r"/Users/[A-Za-z0-9._-]+"), "local user path (/Users/...)"),
    (re.compile(r"/home/[A-Za-z0-9._-]+"), "local user path (/home/...)"),
    (re.compile(r"C:\\\\Users\\\\[A-Za-z0-9._-]+"), "local user path (C:\\Users\\...)"),
    (re.compile(r"ghp_[A-Za-z0-9]{20,}"), "GitHub token"),
    (re.compile(r"sk-[A-Za-z0-9]{20,}"), "API key"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS key"),
]

errors = []
warnings = []


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def fail(message):
    errors.append(message)


def warn(message):
    warnings.append(message)


def parse_frontmatter(text):
    """Return (mapping, body, body_line_offset).

    Only handles the flat `key: value` shape this skill uses; nesting under
    `metadata:` is skipped rather than misparsed.
    """
    if not text.startswith("---"):
        return None, text, 0
    lines = text.splitlines()
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return None, text, 0

    fields = {}
    for line in lines[1:end]:
        if not line.strip() or line.startswith((" ", "\t", "#")):
            continue
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip().strip('"').strip("'")
    body = "\n".join(lines[end + 1:])
    return fields, body, end + 1


def linked_paths(text, prefix):
    return set(re.findall(re.escape(prefix) + r"([A-Za-z0-9._/-]+\.md)", text))


def check_skill(expected=None):
    if not os.path.exists(SKILL):
        fail("SKILL.md is missing")
        return ""
    text = read(SKILL)
    fields, body, _ = parse_frontmatter(text)

    if fields is None:
        fail("SKILL.md has no `---` frontmatter block")
        return text

    name = fields.get("name")
    description = fields.get("description")

    if not name:
        fail("frontmatter is missing `name`")
    else:
        directory = os.path.basename(ROOT)
        if expected:
            if name != expected:
                fail(f"frontmatter name '{name}' != expected '{expected}'")
        elif name != directory:
            warn(
                f"installed under '{directory}'; the skill ID will be "
                f"'{directory}', not '{name}' from the frontmatter"
            )
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
            fail(f"name '{name}' is not lowercase kebab-case")

    if not description:
        fail("frontmatter is missing `description` (the skill will not be advertised)")
    else:
        if len(description) < MIN_DESCRIPTION:
            fail(f"description is {len(description)} chars; needs at least {MIN_DESCRIPTION}")
        if len(description) > MAX_DESCRIPTION:
            fail(f"description is {len(description)} chars; limit {MAX_DESCRIPTION}")
        if not re.search(r"\b(use|when)\b", description, re.IGNORECASE):
            warn("description does not say when to use the skill")

    if not re.search(r"^# ", body, re.MULTILINE):
        fail("body has no H1 heading")

    lines = text.count("\n") + 1
    if lines > MAX_SKILL_LINES:
        fail(f"SKILL.md is {lines} lines; budget is {MAX_SKILL_LINES} (split into references/)")

    return text


def check_references(skill_text):
    if not os.path.isdir(REFS_DIR):
        fail("references/ directory is missing")
        return
    on_disk = {f for f in os.listdir(REFS_DIR) if f.endswith(".md")}
    if not on_disk:
        fail("references/ contains no markdown files")
    linked = linked_paths(skill_text, "references/")

    for missing in sorted(linked - on_disk):
        fail(f"SKILL.md links references/{missing}, which does not exist")
    for orphan in sorted(on_disk - linked):
        fail(f"references/{orphan} exists but SKILL.md never links it")

    for filename in sorted(on_disk):
        path = os.path.join(REFS_DIR, filename)
        body = read(path)
        if len(body.strip()) < 200:
            fail(f"references/{filename} is suspiciously short ({len(body.strip())} chars)")
        if not re.search(r"^# ", body, re.MULTILINE):
            fail(f"references/{filename} has no H1 heading")

    for other in sorted(on_disk):
        for cross in linked_paths(read(os.path.join(REFS_DIR, other)), "references/"):
            if cross not in on_disk:
                fail(f"references/{other} links references/{cross}, which does not exist")


def check_readme():
    if not os.path.exists(README):
        fail("README.md is missing")
        return
    text = read(README)
    targets = set(re.findall(r"\[[^\]]*\]\(([^)#][^)\s]*)\)", text))
    for target in sorted(targets):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        if target not in os.listdir(ROOT) and not os.path.exists(os.path.join(ROOT, target)):
            fail(f"README.md links {target}, which does not exist")


def check_leaks(paths):
    for path in paths:
        if not os.path.exists(path):
            continue
        text = read(path)
        for pattern, label in LEAK_PATTERNS:
            for match in pattern.findall(text):
                fail(f"{os.path.relpath(path, ROOT)} leaks {label}: {match}")


def main():
    expected = sys.argv[1] if len(sys.argv) > 1 else None
    skill_text = check_skill(expected)
    check_references(skill_text)
    check_readme()
    check_leaks([SKILL, README] + [
        os.path.join(REFS_DIR, f) for f in sorted(os.listdir(REFS_DIR))
        if f.endswith(".md")
    ] if os.path.isdir(REFS_DIR) else [SKILL, README])

    for message in warnings:
        print(f"warn: {message}")
    for message in errors:
        print(f"error: {message}")

    if errors:
        print(f"\n{len(errors)} problem(s) found")
        return 1
    print("skill package OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
