#!/usr/bin/env python3
"""Reconcile two independent screenshot reviews and validate their report."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from reconciliation_rules import (
    TASK_IMPACTS, has_hierarchy_fix, hierarchy_fix_needed, same_cause, valid_fix_changes,
    valid_identity,
)


BASIS_SECTIONS = {
    "potential_ux": "Significant UX risks",
    "observed_ux": "UX findings",
    "observed_ui": "UI findings",
}
PRIORITIES = ("critical", "high", "medium", "low", "note")
REQUIRED_FIELDS = ("title", "condition", "cause", "evidence", "impact", "verification")
MERGE_KEY = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*(?:/[a-z0-9]+(?:-[a-z0-9]+)*){2}")
VALIDATOR = Path(__file__).with_name("validate-reconciliation.py")
FIX_FIELDS = ("recommendation", "addresses_cause", "verification")
HIERARCHY_REVISION = (
    "Specify the rendered emphasis, size, position or treatment to change."
)
HIERARCHY_VERIFICATION = (
    "Compare the same elements at the captured size and state. Confirm that the task-defining element leads."
)


def normalized_text(value):
    return " ".join(value.split())


def require_text(row, field, label):
    value = row.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}.{field} must contain text.")


def read_review(path, source, prefix):
    review = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(review, dict) or not isinstance(review.get("findings"), list):
        raise ValueError(f"{path} must contain a findings array.")
    for field in ("coverage", "visual_direction"):
        require_text(review, field, path)
    for number, row in enumerate(review["findings"], 1):
        label = f"{path} finding {number}"
        if not isinstance(row, dict):
            raise ValueError(f"{label} must be an object.")
        basis = row.get("evidence_basis")
        priority = row.get("priority")
        if basis not in tuple(BASIS_SECTIONS) or priority not in PRIORITIES:
            raise ValueError(f"{label} must have a supported evidence_basis and priority.")
        fields = REQUIRED_FIELDS
        if basis == "potential_ux":
            fields += ("conditional_context",)
        if priority == "note":
            if basis != "potential_ux":
                raise ValueError(f"{label} can only mark a potential UX risk as a check note.")
        else:
            fields += FIX_FIELDS[:2]
        for field in fields:
            require_text(row, field, label)
        for field in ("rule", "conditional_context", "recommendation", "addresses_cause", "merge_key"):
            if row.get(field) not in (None, ""):
                require_text(row, field, label)
        if row.get("merge_key") and not MERGE_KEY.fullmatch(row["merge_key"]):
            raise ValueError(f"{label}.merge_key must use location/element/defect slugs.")
        if row.get("identity") is not None and not valid_identity(row["identity"]):
            raise ValueError(f"{label}.identity must contain surface, state, elements and failure slugs.")
        if row.get("task_impact") is not None and row["task_impact"] not in TASK_IMPACTS:
            raise ValueError(f"{label}.task_impact must describe a supported level of task impact.")
        if row.get("fix_changes") is not None and not valid_fix_changes(row["fix_changes"]):
            raise ValueError(f"{label}.fix_changes must list supported change types.")
        row.update(id=f"{prefix}-{number}", source=source, rule=row.get("rule") or "Unmapped")
    return review


def priority_key(row):
    impact = row.get("task_impact") or "secondary"
    return (
        row["priority"] != "critical",
        impact == "polish",
        PRIORITIES.index(row["priority"]),
        TASK_IMPACTS.index(impact),
    )


def group_candidates(candidates, *, same_capture=False):
    groups = []
    notes = []
    for row in candidates:
        if row["priority"] == "note":
            notes.append(row)
            continue
        matches = [
            group for group in groups
            if all(same_cause(row, member, same_capture=same_capture) for member in group)
        ]
        if len(matches) == 1:
            matches[0].append(row)
        else:
            groups.append([row])

    # Stable sorting preserves the reviewers' order when priorities are equal.
    ordered = [sorted(group, key=priority_key) for group in groups]
    ordered.sort(key=lambda group: priority_key(group[0]))
    return ordered, notes


def make_decisions(groups, notes):
    decisions = []
    for lead, *duplicates in groups:
        decision = {
            "id": lead["id"],
            "disposition": "retained",
            "conditional_context": lead.get("conditional_context") or None,
        }
        fix = lead
        if any(hierarchy_fix_needed(row) for row in (lead, *duplicates)):
            fix = next((row for row in (lead, *duplicates) if has_hierarchy_fix(row)), None)
        if fix is None:
            decision.update(fix_status="needs_revision", verification=HIERARCHY_VERIFICATION)
        else:
            decision.update({field: fix[field] for field in FIX_FIELDS})
            if fix.get("fix_changes") is not None:
                decision["fix_changes"] = fix["fix_changes"]
            if fix is not lead:
                decision["fix_from"] = fix["id"]
        decisions.append(decision)
        for row in duplicates:
            reason = (
                "Matched evidence basis and recorded cause identity."
                if same_cause(row, lead) else "Matched rendered evidence and corrective targets in the same capture."
            )
            decisions.append({
                "id": row["id"], "disposition": "merged", "merged_into": lead["id"],
                "reason": reason,
            })
    for row in notes:
        decisions.append({
            "id": row["id"], "disposition": "check_note",
            "reason": row["impact"], "verification": row["verification"],
        })
    return decisions


def append_candidate(lines, row, include_verification=True):
    fields = (
        ("Location and state", "condition"), ("Rule", "rule"), ("Evidence", "evidence"),
        ("Cause", "cause"), ("Impact", "impact"), ("Applies if", "conditional_context"),
    )
    if include_verification:
        fields += (("Verification", "verification"),)
    for label, field in fields:
        if row.get(field):
            lines.append(f"- **{label}.** {normalized_text(row[field])}")


def render_report(guided, independent, groups, notes, decisions):
    lines = [
        "# Screenshot review", "", "## Platform coverage", "",
        f"- **Guided review.** {normalized_text(guided['coverage'])}",
        f"- **Independent product designer.** {normalized_text(independent['coverage'])}",
        "- **Runtime.** Unverified from the supplied captures.", "",
    ]
    number = 0
    numbered = {}
    for basis, section in BASIS_SECTIONS.items():
        lines.extend([f"## {section}", ""])
        if basis == "observed_ui":
            direction = list(dict.fromkeys(
                normalized_text(review["visual_direction"]) for review in (guided, independent)
            ))
            for paragraph in direction:
                lines.extend([paragraph, ""])
        matching = [group for group in groups if group[0]["evidence_basis"] == basis]
        if not matching:
            lines.extend(["None identified in the supplied views.", ""])
        for lead, *duplicates in matching:
            title = normalized_text(lead["title"])
            if basis != "potential_ux":
                number += 1
                numbered[lead["id"]] = number
                title = f"{number}. {title}"
            lines.extend([f"### {title} [{lead['id']}]", ""])
            lines.append(f"- **Severity.** {lead['priority'].capitalize()}.")
            append_candidate(lines, lead, include_verification=False)
            decision = decisions[lead["id"]]
            if decision.get("fix_status") == "needs_revision":
                lines.append(f"- **Fix needs revision.** {HIERARCHY_REVISION}")
            else:
                lines.append(f"- **Proposed change.** {normalized_text(decision['recommendation'])}")
                lines.append(f"- **Effect on cause.** {normalized_text(decision['addresses_cause'])}")
            lines.append(f"- **Verification.** {normalized_text(decision['verification'])}")
            if duplicates:
                for row in duplicates:
                    lines.extend(["", f"Additional observation from {row['source']} ({row['id']}).", ""])
                    append_candidate(lines, row, include_verification=False)
            lines.append("")

    if numbered:
        lines.extend(["## Overall priority", ""])
        for lead, *_ in groups:
            if lead["id"] in numbered:
                lines.append(f"- Finding {numbered[lead['id']]}. {normalized_text(lead['title'])}")
        lines.append("")

    if notes:
        lines.extend(["## Check notes", ""])
        for row in notes:
            lines.extend([f"### {normalized_text(row['title'])}", ""])
            append_candidate(lines, row)
            lines.append("")
    return "\n".join(lines)


def projected_rows(groups, decisions):
    findings = []
    risks = []
    for lead, *duplicates in groups:
        decision = decisions[lead["id"]]
        row = {
            "evidence": " ".join(dict.fromkeys(item["evidence"] for item in (lead, *duplicates))),
            "fix": decision.get("recommendation", HIERARCHY_REVISION),
        }
        if lead["evidence_basis"] == "potential_ux":
            row.update(
                consequence=lead["impact"],
                condition=lead["conditional_context"],
                verification=decision["verification"],
            )
            risks.append(row)
        else:
            findings.append(row)
    return {"findings": findings, "risks": risks}


def write_outputs(output, candidates, decisions, report, projection, *, same_capture=False):
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError(f"Output must be a new or empty directory. {output} already contains data.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".reconcile-", dir=output.parent) as directory:
        stage = Path(directory) / output.name
        stage.mkdir()
        for name, payload in (
            ("candidates.json", {"findings": candidates}),
            ("reconciliation.json", {"findings": decisions}),
            ("projection.json", projection),
        ):
            (stage / name).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (stage / "report.md").write_text(report, encoding="utf-8")
        command = [sys.executable, VALIDATOR, stage / "candidates.json", stage / "reconciliation.json", stage / "report.md"]
        if same_capture:
            command.append("--same-capture")
        result = subprocess.run(command, check=False)
        if result.returncode:
            return result.returncode
        stage.replace(output)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guided", type=Path, help="Guided screenshot review JSON")
    parser.add_argument("independent", type=Path, help="Independent product designer review JSON")
    parser.add_argument("output", type=Path, help="New or empty local output directory")
    parser.add_argument("--same-capture", action="store_true", help="Both reviews inspected the same single capture")
    args = parser.parse_args()
    try:
        guided = read_review(args.guided, "the guided review", "G")
        independent = read_review(args.independent, "the product designer review", "P")
        candidates = guided["findings"] + independent["findings"]
        groups, notes = group_candidates(candidates, same_capture=args.same_capture)
        decisions = make_decisions(groups, notes)
        by_id = {decision["id"]: decision for decision in decisions}
        report = render_report(guided, independent, groups, notes, by_id)
        return write_outputs(args.output, candidates, decisions, report, projected_rows(groups, by_id),
                             same_capture=args.same_capture)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
