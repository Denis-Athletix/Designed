#!/usr/bin/env python3
"""Check a Designed audit report against its planned scope."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys


BASE_GROUPS = ("platform", "inventory", "ui", "ux", "anti-slop", "states")
GROUPS = BASE_GROUPS + ("accessibility", "motion", "stress", "consistency", "measurements")
RULE_OPTIONAL = {"platform", "inventory", "measurements"}
MODES = {"quick", "audit", "deep"}
RESULT_STATUSES = ("checked", "issue", "unverified", "na")
STATUSES = RESULT_STATUSES + ("missing",)
OBSERVATION_KINDS = {"observed", "reproduced"}
RESEARCH_KINDS = {"hypothesis", "research-needed"}
PLACEHOLDERS = {
    "checked", "done", "ok", "pass", "passed", "complete", "verified", "issue",
    "screenshot", "measurement", "observed", "looks good", "no issues", "works",
    "works as expected", "see screenshot", "see above", "n/a", "na",
    "none", "unknown", "pending", "tbd", "todo", "unverified", "not applicable",
    "all good", "looks fine", "screenshots attached", "everything looks good",
    "verified as expected", "tested and passed", "see attached screenshot",
}
REFERENCES = Path(__file__).resolve().parents[1] / "references"


def normalize(value):
    return " ".join(value.casefold().split())


def has_detail(value):
    return bool(value.strip(" ._-/!?:")) and normalize(value).strip(" ._!?:") not in PLACEHOLDERS


def has_observation(value):
    # This tests specificity only. Actual evidence still needs human review.
    words = re.findall(r"\b[^\W\d_]+\b", value)
    return has_detail(value) and len({word.casefold() for word in words}) >= 3


def summarize(statuses):
    counts = Counter(statuses)
    total = sum(counts.values())
    return {
        **{key: counts[key] for key in STATUSES},
        "covered": counts["checked"] + counts["issue"],
        "applicable": total - counts["na"],
        "total": total,
    }


def roll_up(statuses):
    """A group with skipped cases never counts as fully inspected."""
    if not statuses or "missing" in statuses:
        return "missing"
    for status in ("unverified", "issue", "checked"):
        if status in statuses:
            return status
    return "na"


def rule_ids():
    canonical = set()
    for path in REFERENCES.glob("*.md"):
        contents = path.read_text(encoding="utf-8")
        canonical.update(re.findall(r"^### ([A-Z][A-Z0-9]*-\d{2}) — ", contents, re.MULTILINE))
    checklist = (REFERENCES / "anti-slop.md").read_text(encoding="utf-8")
    anti_slop = set(re.findall(r"^\| (SLOP-\d{2}) ", checklist, re.MULTILINE))
    if not canonical or not anti_slop:
        raise ValueError("Cannot load Designed rule IDs from the installed references.")
    return canonical, anti_slop


class AuditValidator:
    def __init__(self):
        self.errors = []
        self.gaps = []

    def object(self, value, location):
        if isinstance(value, dict):
            return value
        self.errors.append(f"{location} must be an object.")
        return {}

    def string(self, row, field, location, *, required=True):
        value = row.get(field, "")
        if not isinstance(value, str) or (required and not value.strip()):
            self.errors.append(f"{location}.{field} must be a nonblank string.")
            return ""
        return value.strip()

    def array(self, row, name, location, *, required=True):
        if name not in row:
            if required:
                self.gaps.append(f"{location}.{name} is missing.")
            return []
        value = row[name]
        if not isinstance(value, list):
            self.errors.append(f"{location}.{name} must be an array.")
            return []
        return value

    def rows(self, document, field, location, *, key="id", required=True):
        indexed = {}
        for index, value in enumerate(self.array(document, field, location, required=required)):
            position = f"{location}.{field}[{index}]"
            row = self.object(value, position)
            row_id = self.string(row, key, position)
            if row_id in indexed:
                self.errors.append(f"{position} duplicates {key} {row_id!r}.")
            elif row_id:
                indexed[row_id] = row
        return indexed

    def rules(self, row, location, known):
        rules = set()
        for rule in self.array(row, "rules", location):
            if not isinstance(rule, str) or rule not in known:
                self.errors.append(f"{location} has an unknown rule {rule!r}.")
            elif rule in rules:
                self.errors.append(f"{location} duplicates rule {rule}.")
            else:
                rules.add(rule)
        return rules

    def evidence_kind(self, row, location):
        if "evidenceKind" not in row:
            return None
        kind = self.string(row, "evidenceKind", location)
        if kind and kind not in OBSERVATION_KINDS | RESEARCH_KINDS:
            self.errors.append(f"{location} has an invalid evidenceKind {kind!r}.")
            return ""
        return kind

    def result_status(self, row, check_id):
        location = f"Result {check_id!r}"
        status = self.string(row, "status", location)
        if status not in RESULT_STATUSES:
            self.errors.append(f"{location} has an invalid status {status!r}.")
            return "unverified"
        evidence = self.string(row, "evidence", location, required=False)
        reason = self.string(row, "reason", location, required=False)
        finding = self.string(row, "finding", location, required=False)
        kind = self.evidence_kind(row, location)
        if kind == "":
            return "unverified"
        if kind in RESEARCH_KINDS:
            if has_observation(reason):
                self.gaps.append(f"{location} remains unverified ({kind}): {reason}")
            else:
                self.gaps.append(f"{location} needs a specific reason for unverified evidence ({kind}).")
            return "unverified"
        if status in {"checked", "issue"} and not has_observation(evidence):
            self.gaps.append(f"{location} lacks specific evidence.")
            return "unverified"
        if status == "issue" and not finding:
            self.gaps.append(f"{location} lacks a finding reference.")
            return "unverified"
        if status in {"na", "unverified"} and not has_observation(reason):
            self.gaps.append(f"{location} needs a specific reason for {status}.")
            return "unverified"
        if status == "unverified":
            self.gaps.append(f"{location} remains unverified: {reason}")
        return status

    def check_fixes(self, report, findings):
        statuses = []
        for finding, row in self.rows(report, "fixes", "Report", key="finding", required=False).items():
            location = f"Fix {finding!r}"
            evidence = self.string(row, "evidence", location, required=False)
            kind = self.evidence_kind(row, location)
            if kind == "":
                statuses.append("unverified")
                continue
            if kind in RESEARCH_KINDS:
                reason = self.string(row, "reason", location, required=False)
                if has_observation(reason):
                    self.gaps.append(f"{location} remains unverified ({kind}): {reason}")
                else:
                    self.gaps.append(f"{location} needs fresh verification evidence ({kind}).")
            elif finding not in findings:
                self.gaps.append(f"{location} does not reference an observed issue.")
            elif not has_observation(evidence) or normalize(evidence) in findings[finding]:
                self.gaps.append(f"{location} needs fresh verification evidence.")
            else:
                statuses.append("checked")
                continue
            statuses.append("unverified")
        return summarize(statuses)

    def check_review(self, report):
        if "review" not in report:
            self.gaps.append("Deep mode requires an independent review.")
            return
        review = self.object(report["review"], "Review")
        author = self.string(report, "author", "Report", required=False)
        reviewer = self.string(review, "reviewer", "Review", required=False)
        evidence = self.string(review, "evidence", "Review", required=False)
        if not has_detail(author) or not has_detail(reviewer) or author.casefold() == reviewer.casefold():
            self.gaps.append("Deep mode requires distinct author and reviewer identities.")
        if not has_observation(evidence):
            self.gaps.append("Independent review lacks specific evidence.")
        for missing in self.array(review, "missing", "Review"):
            if not isinstance(missing, str) or not missing.strip():
                self.errors.append("Review.missing entries must be nonblank strings.")
            else:
                self.gaps.append(f"Independent review identified a gap: {missing.strip()}")

    def check_rules(self, plan, mode, canonical, observations):
        exclusions = set()
        for index, value in enumerate(self.array(plan, "exclusions", "Plan", required=False)):
            location = f"Plan.exclusions[{index}]"
            exclusion = self.object(value, location)
            rules = self.rules(exclusion, location, canonical)
            reason = self.string(exclusion, "reason", location, required=False)
            overlap = rules & (exclusions | observations.keys())
            if overlap:
                self.errors.append(f"{location} overlaps planned checks or exclusions: {', '.join(sorted(overlap))}.")
            if not rules or not has_observation(reason):
                self.gaps.append(f"{location} needs canonical rule IDs and a specific reason.")
            else:
                exclusions.update(rules)
        accounted_for = exclusions | observations.keys()
        missing = canonical - accounted_for if mode == "deep" else set()
        if missing:
            self.gaps.append(f"Deep mode missing canonical rules: {', '.join(sorted(missing))}.")
        statuses = {rule: roll_up(rows) for rule, rows in observations.items()}
        statuses.update(dict.fromkeys(exclusions, "na"))
        statuses.update(dict.fromkeys(missing, "missing"))
        return {
            **summarize(statuses.values()),
            "outstanding_ids": sorted(
                rule for rule, status in statuses.items() if status in {"missing", "unverified"}
            ),
        }

    def validate(self, plan, report):
        plan = self.object(plan, "Plan")
        report = self.object(report, "Report")
        mode = self.string(plan, "mode", "Plan")
        self.string(plan, "scope", "Plan")
        self.string(plan, "platform", "Plan")
        if mode not in MODES:
            self.errors.append(f"Unknown audit mode {mode!r}.")
        required_groups = BASE_GROUPS if mode == "quick" else GROUPS
        canonical, anti_slop = rule_ids()
        inventory = self.rows(plan, "inventory", "Plan")
        checks = self.rows(plan, "checks", "Plan")
        results = self.rows(report, "results", "Report")
        if not inventory:
            self.gaps.append("Plan inventory has no screens.")
        if mode == "quick" and len(inventory) > 1:
            self.errors.append("Quick mode covers one screen.")
        unsourced = set()
        for screen, row in inventory.items():
            source = self.string(row, "source", f"Screen {screen!r}", required=False)
            if not has_detail(source):
                self.gaps.append(f"Screen {screen!r} needs a specific inventory source.")
                unsourced.add(screen)
        for check_id in sorted(results.keys() - checks.keys()):
            self.gaps.append(f"Result {check_id!r} has no planned check.")

        findings = defaultdict(set)
        by_group = defaultdict(list)
        by_subject = defaultdict(list)
        by_state = defaultdict(list)
        by_size = defaultdict(list)
        rules_seen = defaultdict(list)
        checklist_seen = defaultdict(list)
        for check_id, row in checks.items():
            location = f"Check {check_id!r}"
            screen = self.string(row, "screen", location)
            group = self.string(row, "group", location)
            subject = self.string(row, "subject", location)
            state = self.string(row, "state", location)
            size = self.string(row, "size", location)
            self.string(row, "input", location)
            rules = self.rules(row, location, canonical | anti_slop)
            if group not in GROUPS:
                self.errors.append(f"{location} has an unknown group {group!r}.")
            if group == "anti-slop" and len(rules & anti_slop) != 1:
                self.gaps.append(f"{location} needs exactly one Anti-Slop checklist ID.")
                rules -= anti_slop
            elif group not in RULE_OPTIONAL and group != "anti-slop" and not rules & canonical:
                self.gaps.append(f"{location} needs an applicable canonical rule ID.")
            if screen not in inventory:
                self.gaps.append(f"{location} references screen {screen!r} outside the inventory.")
            result = results.get(check_id)
            if result is None:
                self.gaps.append(f"{location} has no result.")
                status = "missing"
            else:
                status = self.result_status(result, check_id)

            if screen not in inventory or group not in GROUPS:
                continue
            by_group[screen, group].append(status)
            by_subject[screen, subject].append(status)
            by_state[screen, subject, state].append(status)
            by_size[screen, size].append(status)
            for rule in rules & canonical:
                rules_seen[rule].append(status)
            if group == "anti-slop":
                for rule in rules & anti_slop:
                    checklist_seen[screen, rule].append(status)
            if status == "issue":
                findings[result["finding"].strip()].add(normalize(result["evidence"]))

        screen_statuses = []
        for screen in inventory:
            in_scope = ["unverified"] if screen in unsourced else []
            for group in GROUPS:
                statuses = by_group.get((screen, group))
                if not statuses and group in required_groups:
                    self.gaps.append(f"Screen {screen!r} has no {group} check.")
                    by_group[screen, group] = statuses = ["missing"]
                if statuses:
                    status = roll_up(statuses)
                    if status == "na" and group in BASE_GROUPS:
                        self.gaps.append(f"Screen {screen!r} has no applicable {group} result.")
                        status = "unverified"
                    in_scope.append(status)
            if mode in {"audit", "deep"}:
                missing = anti_slop - {rule for surface, rule in checklist_seen if surface == screen}
                if missing:
                    self.gaps.append(f"Screen {screen!r} missing Anti-Slop checks: {', '.join(sorted(missing))}.")
                    in_scope.append("missing")
                    for rule in missing:
                        checklist_seen[screen, rule].append("missing")
            screen_statuses.append(roll_up(in_scope))

        if mode == "deep":
            self.check_review(report)
        return {
            "screens": summarize(screen_statuses),
            "groups": {
                group: summarize(status for (screen, key), statuses in by_group.items()
                                 if key == group for status in statuses)
                for group in GROUPS
            },
            "subjects": summarize(roll_up(rows) for rows in by_subject.values()),
            "states": summarize(roll_up(rows) for rows in by_state.values()),
            "sizes": summarize(roll_up(rows) for rows in by_size.values()),
            "anti_slop": summarize(roll_up(rows) for rows in checklist_seen.values()),
            "rules": self.check_rules(plan, mode, canonical, rules_seen),
            "fixes": self.check_fixes(report, findings),
        }


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key {key!r}.")
        result[key] = value
    return result


def load_json(file):
    if file == "-":
        return json.load(sys.stdin, object_pairs_hook=unique_keys)
    return json.loads(Path(file).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", help="plan JSON file, or '-' for combined {plan, report} on stdin")
    parser.add_argument("report", nargs="?", help="report JSON file, or '-' for report JSON on stdin")
    args = parser.parse_args()
    validator = AuditValidator()
    coverage = {}
    try:
        if args.plan == "-" and args.report is None:
            combined = validator.object(load_json("-"), "Input")
            plan, report = combined.get("plan"), combined.get("report")
        elif args.plan != "-" and args.report is not None:
            plan, report = load_json(args.plan), load_json(args.report)
        else:
            raise ValueError("Use PLAN REPORT, PLAN -, or - for combined JSON.")
        coverage = validator.validate(plan, report)
    except (OSError, ValueError, RecursionError) as error:
        validator.errors.append(str(error))
    status, code = (
        ("INVALID", 2) if validator.errors else
        ("PARTIAL", 1) if validator.gaps else
        ("COMPLETE", 0)
    )
    print(json.dumps({
        "status": status,
        "coverage": coverage,
        "problems": validator.errors + validator.gaps,
    }, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
