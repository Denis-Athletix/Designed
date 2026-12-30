"""Print applicable Designed recipes and canonical rule blocks as Markdown."""

import argparse
from collections import defaultdict
from pathlib import Path
import re
import sys

REFERENCES = Path(__file__).resolve().parents[1] / "references"
RULE_HEADING = re.compile(r"^### ([A-Z][A-Z0-9]*-\d{2}) — ", re.MULTILINE)
RECIPE_IDS = re.compile(r"^- \*\*Rules\*\* — (.+)$", re.MULTILINE)
FIELD_LINE = re.compile(r"^- \*\*(\w+)\*\* — ", re.MULTILINE)
DETAIL_LINE = re.compile(r"^  - \*\*([^*]+)\*\* — ")
RULE_FILES = (
    "commerce", "controls", "design-systems", "media", "motion", "rules", "screen", "ux", "workflows",
)
MODE_RULES = {
    "create": (
        "SCREEN-01", "SCREEN-02", "SCREEN-03", "SCREEN-07",
        "UX-02", "UX-04", "UX-05", "UX-09", "BADGE-01",
    ),
    "improve": (
        "SCREEN-01", "SCREEN-02", "SCREEN-03", "SCREEN-07", "SCREEN-08", "SCREEN-13",
        "UX-02", "UX-04", "UX-05", "UX-06", "UX-09", "BADGE-01",
    ),
    "audit": (
        "UX-01", "UX-02", "UX-04", "UX-05", "UX-06", "UX-09",
        "SCREEN-01", "SCREEN-02", "SCREEN-12",
    ),
    "persona": ("UX-01", "UX-04", "UX-05", "UX-06", "UX-09", "SCREEN-12"),
}
MOTION_RULES = {
    "scroll": ("SCREEN-08", "MOTION-01"),
    "navigation": ("SCREEN-08", "MOTION-02"),
    "shared-element": ("SCREEN-08", "MOTION-03"),
    "cards": ("SCREEN-08", "MOTION-04"),
}
PLATFORM_SECTIONS = {
    "web": ("Web and hybrid surfaces",),
    "hybrid": ("Web and hybrid surfaces",),
    "ios": ("Apple foundations", "iOS"),
    "ipados": ("Apple foundations", "iPadOS"),
    "macos": ("Apple foundations", "macOS"),
    "android": ("Android foundations", "Android window layouts"),
    "android-desktop": ("Android foundations", "Android window layouts", "Android desktop windows"),
    "foldable": ("Android foundations", "Android window layouts", "Foldable and posture changes"),
}
STAGE_RULE_FIELDS = {
    "designer": ("Do",),
    "critic": ("When", "Avoid"),
    "revision": ("Verify",),
    "final": ("Verify",),
}
STAGE_RULES = ("CHOICE-02", "CARD-02", "SURFACE-01")
SHARED_STAGE_DETAILS = {
    "SCREEN-01": ("Competing actions",),
    "SCREEN-02": ("Priority under compression", "Measure task placement"),
    "CHOICE-02": ("Component choice",),
    "CARD-02": ("Accent edges",),
    "SURFACE-01": ("Selection cues",),
}
STAGE_RULE_DETAILS = {
    "designer": {
        "SCREEN-01": ("Hierarchy by state", "Visual subtraction"),
        "SCREEN-03": ("Type scale",),
    },
    "critic": {
        "SCREEN-01": ("Dominant visual cues", "Visual subtraction"),
        "SCREEN-03": ("Type scale",),
    },
    "revision": {},
    "final": {
        "SCREEN-01": ("Dominant visual cues",),
        "SCREEN-03": ("Type scale",),
    },
}
STAGE_RECIPE_FIELDS = {
    "designer": ("Build",),
    "critic": (),
    "revision": ("Exercise",),
    "final": ("Exercise",),
}


def sections(source, level):
    """Yield a heading's title and text up to the next heading at its level or above."""
    headings = list(re.finditer(rf"^(#{{1,{level}}}) (.+)$", source, re.MULTILINE))
    for index, heading in enumerate(headings):
        if len(heading[1]) == level:
            end = headings[index + 1].start() if index + 1 < len(headings) else len(source)
            yield heading[2], source[heading.start():end].strip()


def load_recipes():
    recipes = {}
    for title, block in sections((REFERENCES / "recipes.md").read_text(encoding="utf-8"), 2):
        name = title.lower().replace(" ", "-")
        if name in recipes:
            raise ValueError(f"Duplicate recipe {name}")
        rules = RECIPE_IDS.findall(block)
        if len(rules) != 1 or not rules[0].split():
            raise ValueError(f"Recipe {name} requires one Rules line with canonical IDs")
        recipes[name] = (block, rules[0].split())
    return recipes


def load_rules():
    rules = {}
    for filename in RULE_FILES:
        source_name = f"{filename}.md"
        source = (REFERENCES / source_name).read_text(encoding="utf-8")
        for _, block in sections(source, 3):
            heading = RULE_HEADING.match(block)
            if heading is None:
                continue
            rule_id = heading[1]
            if rule_id in rules:
                raise ValueError(f"Duplicate canonical rule {rule_id}")
            rules[rule_id] = (source_name, block)
    return rules


def compact_block(block, fields, details=()):
    """Keep the heading and selected canonical fields and named details."""
    lines = {match[1]: line for line in block.splitlines() if (match := FIELD_LINE.match(line))}
    detail_lines = {match[1]: line.lstrip() for line in block.splitlines()
                    if (match := DETAIL_LINE.match(line))}
    return "\n".join([block.splitlines()[0], "", *(lines[field] for field in fields),
                      *(detail_lines[name] for name in details)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipes", metavar="RECIPE", nargs="*", help="recipe names from --list")
    parser.add_argument("--list", action="store_true", help="list available recipe names")
    parser.add_argument("--mode", choices=MODE_RULES, help="also include the mode's baseline rule blocks")
    parser.add_argument("--stage", choices=STAGE_RULE_FIELDS,
                        help="print compact guidance for a Create or Improve stage")
    parser.add_argument("--platform", choices=PLATFORM_SECTIONS, action="append",
                        default=[], help="include a platform's applicable sections; repeat for hybrid layers")
    parser.add_argument("--rule", metavar="ID", action="append", default=[],
                        help="include an additional canonical block; repeat as needed")
    parser.add_argument("--motion", choices=MOTION_RULES, action="append", default=[],
                        help="include rules for an applicable motion pattern; repeat as needed")
    args = parser.parse_args()
    if args.stage and (args.mode not in ("create", "improve") or args.list):
        parser.error("--stage requires --mode create or --mode improve and cannot be used with --list")

    try:
        recipes = load_recipes()
        rules = load_rules()
        for ids in (STAGE_RULES, *MODE_RULES.values(), *MOTION_RULES.values(),
                    *(value[1] for value in recipes.values())):
            unknown = set(ids) - rules.keys()
            if unknown:
                raise ValueError(f"Unknown canonical rule mapping: {', '.join(sorted(unknown))}")
        platform_sections = dict(sections((REFERENCES / "platforms.md").read_text(encoding="utf-8"), 2))
        for titles in PLATFORM_SECTIONS.values():
            unknown = set(titles) - platform_sections.keys()
            if unknown:
                raise ValueError(f"Unknown platform heading: {', '.join(sorted(unknown))}")
        stage = None
        stage_checks = []
        if args.stage:
            stages = dict(sections((REFERENCES / "design-stages.md").read_text(encoding="utf-8"), 2))
            title = "Final visual review" if args.stage == "final" else args.stage.title()
            stage = stages.get(title)
            if not stage:
                raise ValueError(f"Missing design stage: {args.stage}")
        if args.stage == "revision":
            stage_checks.append(stages["Final visual review"])
        if args.stage in ("revision", "final"):
            for file_name, title in (("create-improve.md", "Verify observable behavior"),
                                     ("anti-slop.md", "Final review for Create and Improve")):
                source = (REFERENCES / file_name).read_text(encoding="utf-8")
                block = dict(sections(source, 2)).get(title)
                if not block:
                    raise ValueError(f"Missing section in {file_name}: {title}")
                stage_checks.append(block)
    except (KeyError, OSError, ValueError) as error:
        parser.error(str(error))

    if args.list:
        print("\n".join(recipes))
        return 0
    if not (args.recipes or args.mode or args.platform or args.rule or args.motion):
        parser.error("provide a recipe, mode, platform, rule or motion pattern, or use --list")
    for name in args.recipes:
        if name not in recipes:
            parser.error(f"unknown recipe {name!r}; use --list")
    for rule_id in args.rule:
        if rule_id not in rules:
            parser.error(f"unknown canonical rule {rule_id!r}")

    selected_recipes = {name: recipes[name] for name in args.recipes}
    selected_ids = [*MODE_RULES.get(args.mode, ()), *args.rule]
    if args.stage:
        selected_ids.extend(STAGE_RULES)
    for pattern in args.motion:
        selected_ids.extend(MOTION_RULES[pattern])
    for _, ids in selected_recipes.values():
        selected_ids.extend(ids)
    grouped_rules = defaultdict(list)
    for rule_id in dict.fromkeys(selected_ids):
        source_name, block = rules[rule_id]
        if args.stage:
            details = (STAGE_RULE_DETAILS[args.stage].get(rule_id, ())
                       + SHARED_STAGE_DETAILS.get(rule_id, ()))
            block = compact_block(block, STAGE_RULE_FIELDS[args.stage], details)
        grouped_rules[source_name].append(block)

    output = ["# Designed guidance"]
    if stage:
        output.append(stage)
    output.extend(stage_checks)
    if args.platform:
        titles = dict.fromkeys(title for platform in args.platform for title in PLATFORM_SECTIONS[platform])
        output.extend(["# Platforms", *(platform_sections[title] for title in titles)])
    if args.stage:
        recipe_fields = STAGE_RECIPE_FIELDS[args.stage]
        if selected_recipes and recipe_fields:
            output.extend(["# Selected recipes",
                           *(compact_block(block, recipe_fields) for block, _ in selected_recipes.values())])
    elif selected_recipes:
        output.extend(["# Selected recipes", *(block for block, _ in selected_recipes.values())])
    if grouped_rules:
        output.append("# Canonical rule excerpts" if args.stage else "# Canonical rules")
        for source_name, blocks in grouped_rules.items():
            output.extend([f"## {source_name}", *blocks])
    print("\n\n".join(output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
