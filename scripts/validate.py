"""Validate the package and the Markdown conventions used by Designed."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "designed"
MANIFEST = SKILL / "manifest.json"
RULE_FILES = (
    "commerce", "controls", "design-systems", "media", "motion", "rules", "screen", "ux", "workflows",
)
RULE_ID = r"[A-Z][A-Z0-9]*-\d{2}"
REFERENCE = re.compile(r"\b[A-Z][A-Z0-9]*-\d+\b")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
INLINE_LINK = re.compile(r'\]\(\s*(?:<([^>]+)>|([^\s)]+))(?:\s+"[^"]*")?\s*\)')
REFERENCE_LINK = re.compile(r'^\s*\[[^\]]+\]:\s*(?:<([^>]+)>|(\S+))')
FIELDS = ("When", "Avoid", "Do", "Verify")


def markdown_lines(source):
    """Yield source lines outside fenced code blocks with their original numbers."""
    fence = None
    for number, line in enumerate(source.splitlines(), 1):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
        elif marker:
            fence = marker[1]
        else:
            yield number, line


def heading_anchors(source):
    used = set()
    for _, line in markdown_lines(source):
        heading = HEADING.match(line)
        if heading:
            slug = re.sub(r"[^\w\- ]", "", heading[2].lower()).replace(" ", "-")
            anchor = slug
            suffix = 0
            while anchor in used:
                suffix += 1
                anchor = f"{slug}-{suffix}"
            used.add(anchor)
    return used


def check_links(documents, report):
    anchors = {path: heading_anchors(source) for path, source in documents.items()}
    count = 0
    for path, source in documents.items():
        boundary = SKILL if path.is_relative_to(SKILL) else ROOT
        for number, line in markdown_lines(source):
            # Ignore link-like text in inline code.
            line = re.sub(r"(`+).*?\1", "", line)
            links = list(INLINE_LINK.finditer(line))
            definition = REFERENCE_LINK.match(line)
            if definition:
                links.append(definition)
            for link in links:
                destination = link[1] or link[2]
                pieces = urlsplit(destination)
                if pieces.scheme or pieces.netloc:
                    continue
                count += 1
                target = (path.parent / unquote(pieces.path)).resolve() if pieces.path else path
                if not target.is_relative_to(boundary) or not target.exists():
                    report(path, number, f"Invalid local link {destination!r}")
                elif pieces.fragment and target.suffix.lower() == ".md":
                    if target not in anchors:
                        anchors[target] = heading_anchors(target.read_text(encoding="utf-8"))
                    if unquote(pieces.fragment) not in anchors[target]:
                        report(path, number, f"Unknown Markdown anchor in {destination!r}")
    return count


def check_metadata(source, report):
    path = SKILL / "SKILL.md"
    frontmatter = re.match(r"\A---\n(.*?)\n---\n", source, re.DOTALL)
    if not frontmatter:
        report(path, 1, "Expected frontmatter delimited by ---")
        return
    # The release uses plain, single-line scalar values.
    entries = {}
    for number, line in enumerate(frontmatter[1].splitlines(), 2):
        field = re.fullmatch(r"([a-z][a-z0-9-]*): (\S.*)", line)
        if not field or field[1] in entries:
            report(path, number, "Expected a unique frontmatter key with a scalar value")
            continue
        entries[field[1]] = field[2].strip()
    if entries.get("name") != SKILL.name:
        report(path, 2, f"Skill name must match its directory ({SKILL.name})")
    if not 1 <= len(entries.get("description", "")) <= 1024:
        report(path, 3, "Skill description must contain 1 to 1024 characters")
    if len(source.splitlines()) > 500:
        report(path, 1, "SKILL.md must fit within 500 lines")


def check_release_files(report):
    for path in (ROOT / "LICENSE", SKILL / "LICENSE"):
        if not path.is_file():
            report(path, 1, "Missing license")
            return
    if (ROOT / "LICENSE").read_bytes() != (SKILL / "LICENSE").read_bytes():
        report(SKILL / "LICENSE", 1, "The skill must carry the same license as the repository")

    package = ROOT / "package.json"
    lock = ROOT / "package-lock.json"
    try:
        manifest = json.loads(package.read_text(encoding="utf-8"))
        lockfile = json.loads(lock.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        report(package, 1, f"Cannot read test dependency metadata ({error})")
        return
    if manifest.get("name") != SKILL.name or manifest.get("private") is not True:
        report(package, 1, "The test dependency manifest must be private and named designed")
    version = manifest.get("version", "")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version) or lockfile.get("version") != version:
        report(lock, 1, "Expected the same release version in the manifest and lockfile")


def check_rules(documents, report):
    canonical = Counter()
    for filename in RULE_FILES:
        path = SKILL / "references" / f"{filename}.md"
        rules = list(re.finditer(r"^### (.+)$", documents.get(path, ""), re.MULTILINE))
        if not rules:
            report(path, 1, "Expected one or more rule headings")
        for index, rule in enumerate(rules):
            source = documents[path]
            line = source.count("\n", 0, rule.start()) + 1
            heading = re.fullmatch(fr"({RULE_ID}) — (\S.*)", rule[1])
            if heading is None or heading[1].startswith("SLOP-"):
                report(path, line, "Expected a canonical rule heading (ID — Title)")
                continue
            canonical[heading[1]] += 1
            if canonical[heading[1]] > 1:
                report(path, line, f"Duplicate rule ID {heading[1]}")
            end = rules[index + 1].start() if index + 1 < len(rules) else len(source)
            blocks = re.findall(r"^- \*\*([A-Z][a-z]+)\*\*(.*)$", source[rule.end():end], re.MULTILINE)
            labels = tuple(label for label, field in blocks if re.fullmatch(r" — \S.*", field))
            if len(blocks) != len(FIELDS) or labels != FIELDS:
                report(path, line, f"{heading[1]} needs one When, Avoid, Do and Verify field in order")

    checklist = set()
    path = SKILL / "references" / "anti-slop.md"
    for line, row in markdown_lines(documents.get(path, "")):
        if not row.startswith("|") or row.startswith(("| Check |", "|---")):
            continue
        item = re.fullmatch(r"\| (SLOP-\d{2}) \S[^|]* \| ([^|]+) \| \S[^|]* \| \S[^|]* \|", row)
        if not item:
            report(path, line, "Expected a checklist ID, canonical rule, signal and keep condition")
            continue
        if item[1] in checklist:
            report(path, line, f"Duplicate checklist ID {item[1]}")
        checklist.add(item[1])
        if item[2] not in canonical:
            report(path, line, f"Unknown canonical rule mapping {item[2]!r}")
    if not checklist:
        report(path, 1, "Expected Anti-Slop checklist entries")

    known = {*canonical, *checklist}
    for path, source in documents.items():
        if path.is_relative_to(SKILL):
            for line, contents in markdown_lines(source):
                for reference in sorted(set(REFERENCE.findall(contents)) - known):
                    report(path, line, f"Unknown rule or checklist ID {reference}")
    return len(canonical), len(checklist)


def payload_files(directory):
    for path in directory.iterdir():
        if path.is_symlink():
            raise ValueError(f"Symlink in the skill payload: {path.relative_to(SKILL)}")
        if path == MANIFEST:
            if not path.is_file():
                raise ValueError("The manifest must be a regular file")
        elif path.is_dir():
            if path.name != "__pycache__":
                yield from payload_files(path)
        elif path.is_file():
            if path.name != ".DS_Store":
                yield path
        else:
            raise ValueError(f"Unsupported item in the skill payload: {path.relative_to(SKILL)}")


def manifest_contents():
    if SKILL.is_symlink() or not SKILL.is_dir():
        raise ValueError("The skill payload must be a regular directory")
    entries = {
        path.relative_to(SKILL).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in payload_files(SKILL)
    }
    return (json.dumps(entries, indent=2, sort_keys=True) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-manifest", action="store_true",
                        help="Regenerate the payload manifest after validating the skill")
    args = parser.parse_args()

    failures = []

    def report(path, line, message):
        failures.append(f"{path.relative_to(ROOT)}:{line}: {message}")

    try:
        manifest = manifest_contents()
        if not args.write_manifest and (
            not MANIFEST.exists() or MANIFEST.read_bytes() != manifest
        ):
            report(MANIFEST, 1, "Run python3 scripts/validate.py --write-manifest to refresh the payload manifest")
    except (OSError, ValueError) as error:
        print(f"{MANIFEST.relative_to(ROOT)}:1: Cannot validate the payload manifest ({error})", file=sys.stderr)
        return 1

    paths = {
        *ROOT.glob("*.md"),
        *ROOT.glob("docs/**/*.md"),
        *ROOT.glob("examples/**/*.md"),
        *SKILL.rglob("*.md"),
    }
    documents = {path: path.read_text(encoding="utf-8") for path in sorted(paths)}

    check_metadata(documents.get(SKILL / "SKILL.md", ""), report)
    check_release_files(report)
    rule_count, checklist_count = check_rules(documents, report)
    links = check_links(documents, report)
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    if args.write_manifest:
        MANIFEST.write_bytes(manifest)
    print(f"Validated the payload manifest, skill metadata, {links} local links, {rule_count} rules, "
          f"and {checklist_count} Anti-Slop checks across {len(documents)} Markdown files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
