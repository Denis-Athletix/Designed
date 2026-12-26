#!/usr/bin/env python3
"""Check that a Designed report preserves every retained finding."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

from reconciliation_rules import has_hierarchy_fix, hierarchy_fix_needed, same_cause, valid_identity


FINDING_ID = r"[A-Za-z0-9_-]+"
SECTIONS = {
    "observed_ui": "UI findings",
    "observed_ux": "UX findings",
    "potential_ux": "Significant UX risks",
}
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)\s*$")
FINDING_HEADING = re.compile(rf"^(.+?)\s+\[({FINDING_ID})\]$")
NUMBERED = re.compile(r"^([0-9]+)\.\s+\S")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def read_findings(path, label, errors):
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict) or not isinstance(document.get("findings"), list):
        errors.append(f"{label}.findings must be an array.")
        return {}

    findings = {}
    for index, row in enumerate(document["findings"]):
        finding_id = row.get("id") if isinstance(row, dict) else None
        if not isinstance(finding_id, str) or not re.fullmatch(FINDING_ID, finding_id):
            errors.append(f"{label}.findings[{index}] must have a valid ID.")
        elif finding_id in findings:
            errors.append(f"{label} has duplicate ID {finding_id}.")
        else:
            findings[finding_id] = row
    return findings


def require_text(row, fields, label, errors):
    for field in fields:
        if not nonblank(row.get(field)):
            errors.append(f"{label}.{field} must contain text.")


def report_findings(report):
    section = None
    fence = None
    current = None
    has_body = False
    for line in HTML_COMMENT.sub("", report).splitlines():
        marker = FENCE.match(line)
        if fence is not None:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        heading = HEADING.match(line)
        if not heading:
            if current and any(character.isalnum() for character in line):
                has_body = True
            continue
        hashes, title = heading.groups()
        if len(hashes) <= 3 and current is not None:
            yield (*current, has_body)
            current = None
            has_body = False
        if len(hashes) <= 2:
            section = title if len(hashes) == 2 else None
        if len(hashes) == 3:
            finding = FINDING_HEADING.fullmatch(title)
            if finding:
                match = NUMBERED.match(finding[1])
                number = int(match[1]) if match else None
                current = finding[2], section, number
    if current is not None:
        yield (*current, has_body)


def check_merge(finding_id, candidate, decision, candidates, decisions, errors, *, same_capture=False):
    target = decision.get("merged_into")
    if not isinstance(target, str) or decisions.get(target, {}).get("disposition") != "retained":
        errors.append(f"{finding_id} must merge into a retained finding.")
        return
    target_candidate = candidates.get(target, {})
    if not same_cause(candidate, target_candidate, same_capture=same_capture):
        errors.append(f"{finding_id} must share the cause and evidence basis of {target}.")


def validate(candidates, decisions, report, errors, *, same_capture=False):
    for finding_id in sorted(candidates.keys() - decisions.keys()):
        errors.append(f"Missing decision for candidate {finding_id}.")
    for finding_id in sorted(decisions.keys() - candidates.keys()):
        errors.append(f"Decision for unknown candidate {finding_id}.")

    hierarchy_findings = set()
    for finding_id, candidate in candidates.items():
        if hierarchy_fix_needed(candidate):
            decision = decisions.get(finding_id, {})
            target = decision.get("merged_into") if decision.get("disposition") == "merged" else finding_id
            if isinstance(target, str):
                hierarchy_findings.add(target)

    retained = set()
    for finding_id, candidate in candidates.items():
        label = f"Candidate {finding_id}"
        basis = candidate.get("evidence_basis")
        if not isinstance(basis, str) or basis not in SECTIONS:
            errors.append(f"{label} has an invalid evidence_basis.")
        if candidate.get("identity") is not None and not valid_identity(candidate["identity"]):
            errors.append(f"{label}.identity must contain surface, state, elements and failure slugs.")
        require_text(candidate, ("condition", "rule", "cause", "evidence"), label, errors)

        decision = decisions.get(finding_id, {})
        disposition = decision.get("disposition")
        label = f"Decision {finding_id}"
        if disposition == "retained":
            retained.add(finding_id)
            require_text(decision, ("verification",), label, errors)
            fix_status = decision.get("fix_status")
            if fix_status == "needs_revision" and finding_id in hierarchy_findings:
                if decision.get("recommendation") or decision.get("addresses_cause"):
                    errors.append(f"{label} must withhold the recommendation pending revision.")
            else:
                require_text(decision, ("recommendation", "addresses_cause"), label, errors)
                if fix_status is not None:
                    errors.append(f"{label} has an invalid fix_status.")
                if finding_id in hierarchy_findings and not has_hierarchy_fix(decision):
                    errors.append(f"{label}.fix_changes must address visual_hierarchy.")
            if basis == "potential_ux" or decision.get("conditional_context") is not None:
                require_text(decision, ("conditional_context",), label, errors)
        elif disposition == "rejected":
            counterevidence = decision.get("counterevidence")
            if isinstance(counterevidence, dict):
                require_text(counterevidence, ("evidence", "reason"),
                             f"{label}.counterevidence", errors)
            else:
                errors.append(f"{label} requires specific counterevidence.")
        elif disposition == "merged":
            check_merge(finding_id, candidate, decision, candidates, decisions, errors, same_capture=same_capture)
        elif disposition == "check_note":
            if basis != "potential_ux":
                errors.append(f"{label} can only defer a potential UX risk to check notes.")
            require_text(decision, ("reason", "verification"), label, errors)
        elif finding_id in decisions:
            errors.append(f"{label} has an invalid disposition.")

    reported = Counter()
    observed_numbers = {}
    for finding_id, section, number, has_body in report_findings(report):
        if finding_id not in retained:
            errors.append(f"Report heading {finding_id} has no retained decision.")
            continue
        reported[finding_id] += 1
        basis = candidates[finding_id].get("evidence_basis")
        expected_section = SECTIONS.get(basis) if isinstance(basis, str) else None
        if expected_section is not None and section != expected_section:
            errors.append(f"Report heading {finding_id} belongs under {expected_section}.")
        if (number is not None) == (basis == "potential_ux"):
            errors.append(f"Report heading {finding_id} has incorrect numbering for {basis}.")
        if number is not None and basis != "potential_ux":
            if number in observed_numbers:
                errors.append(f"Report headings {observed_numbers[number]} and {finding_id} "
                              f"share finding number {number}.")
            observed_numbers[number] = finding_id
        if not has_body:
            errors.append(f"Retained finding {finding_id} has no visible report body.")

    for finding_id in sorted(retained):
        if reported[finding_id] == 0:
            errors.append(f"Retained finding {finding_id} is missing from the report.")
        elif reported[finding_id] > 1:
            errors.append(f"Retained finding {finding_id} has multiple report headings.")
    return len(retained)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidates", type=Path, help="Candidate inventory JSON")
    parser.add_argument("decisions", type=Path, help="Reconciliation decisions JSON")
    parser.add_argument("report", type=Path, help="Draft Markdown report")
    parser.add_argument("--same-capture", action="store_true", help="Both reviews inspected the same single capture")
    args = parser.parse_args()

    errors = []
    try:
        candidates = read_findings(args.candidates, "Candidates", errors)
        decisions = read_findings(args.decisions, "Decisions", errors)
        report = args.report.read_text(encoding="utf-8")
        retained = validate(candidates, decisions, report, errors, same_capture=args.same_capture)
    except (OSError, ValueError) as error:
        errors.append(str(error))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Validated {len(candidates)} candidates and {retained} retained findings.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
