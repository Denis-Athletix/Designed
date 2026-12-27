#!/usr/bin/env python3
"""Stage and promote a verified, isolated visual rollback candidate."""

import argparse
from contextlib import contextmanager
import fcntl
import hashlib
from itertools import combinations
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
import tempfile


EXCLUDED_DIRECTORIES = {"node_modules", "__pycache__"}
CONDITION_FIELDS = {"screen", "viewport", "theme", "state", "data"}
CHECK_KINDS = {"regression", "preserved", "anti-slop"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def regular_file(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as handle:
        before = os.fstat(handle.fileno())
        require(stat.S_ISREG(before.st_mode), f"Expected a regular file: {path}")
        content = handle.read()
        after = os.fstat(handle.fileno())
    require((before.st_size, before.st_ctime_ns, before.st_mtime_ns)
            == (after.st_size, after.st_ctime_ns, after.st_mtime_ns),
            f"File changed while reading: {path}")
    return content, stat.S_IMODE(after.st_mode), after.st_nlink


def fingerprint(content, mode):
    return [hashlib.sha256(content).hexdigest(), mode]


def digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def source_root(value):
    path = Path(value).absolute()
    require(path.is_dir() and path.resolve() == path, f"Invalid or linked source root: {path}")
    return path


def disjoint(first, second):
    return not (first.is_relative_to(second) or second.is_relative_to(first))


def external_file(value, live, candidate):
    path = Path(value).absolute()
    require(path == path.resolve(), f"Use a canonical path without symlinks: {path}")
    require(disjoint(path, live) and disjoint(path, candidate),
            f"Keep rollback records and evidence outside both source trees: {path}")
    return path


def inventory(root, temporary_files=()):
    entries = {}
    pending = [root]
    while pending:
        directory = pending.pop()
        for path in directory.iterdir():
            if path.name == ".git" or path in temporary_files:
                continue
            metadata = path.lstat()
            if stat.S_ISDIR(metadata.st_mode):
                if path.name not in EXCLUDED_DIRECTORIES:
                    pending.append(path)
                continue
            content, mode, _ = regular_file(path)
            entries[path.relative_to(root).as_posix()] = fingerprint(content, mode)
    return entries


def scope_paths(values):
    require(isinstance(values, list) and values, "Declare at least one changed file")
    for value in values:
        path = PurePosixPath(value)
        require(path.as_posix() == value and value != "." and not path.is_absolute()
                and not set(path.parts) & ({"..", ".git"} | EXCLUDED_DIRECTORIES),
                f"Invalid scoped path: {value}")
    require(len(set(values)) == len(values), "Scoped paths must be unique")
    return sorted(values)


def scope_file(root, value):
    path = root / value
    require(path.resolve() == path, f"Linked path in rollback scope: {path}")
    content, mode, links = regular_file(path)
    require(links == 1 and mode & 0o7000 == 0,
            f"Automatic promotion requires a plain file with one link: {path}")
    return content, mode


def checked_plan(plan):
    require(isinstance(plan, list) and plan, "Declare the matched verification checks")
    expected = {}
    for check in plan:
        key = check["id"]
        condition = check["condition"]
        require(isinstance(key, str) and key.strip() and key not in expected,
                "Check IDs must be nonblank and unique")
        require(check["kind"] in CHECK_KINDS, f"Unknown check kind for {key}")
        require(isinstance(condition, dict) and condition.keys() == CONDITION_FIELDS
                and all(isinstance(value, str) and value.strip() for value in condition.values()),
                f"Missing matched conditions for {key}")
        expected[key] = check
    require({check["kind"] for check in plan} == CHECK_KINDS,
            "Plan regression, preserved outcome and Anti-Slop checks")
    return expected


def read_record(path):
    content, _, _ = regular_file(path)
    return json.loads(content)


def source_state(live, candidate, paths):
    before = inventory(live)
    after = inventory(candidate)
    differences = {name for name in before.keys() | after.keys() if before.get(name) != after.get(name)}
    require(differences == set(paths), "Candidate differences must exactly match the declared paths")
    for name in paths:
        require(name in before and name in after, f"Both trees must contain the scoped file: {name}")
        require(before[name][1] == after[name][1], f"File mode changed for {name}")
        for root, entries in ((live, before), (candidate, after)):
            require(fingerprint(*scope_file(root, name)) == entries[name],
                    f"Scoped file changed during snapshot: {name}")
    return before, after


def stage(args):
    live = source_root(args.live)
    candidate = source_root(args.candidate)
    require(disjoint(live, candidate), "Live and candidate trees must be separate")
    receipt_path = external_file(args.receipt, live, candidate)
    paths = scope_paths(args.paths)
    plan_path = external_file(args.plan, live, candidate)
    plan = list(checked_plan(read_record(plan_path)["checks"]).values())
    before, after = source_state(live, candidate, paths)
    receipt = {
        "version": 1, "status": "staged", "live": str(live), "candidate": str(candidate),
        "live_hash": digest(before), "candidate_hash": digest(after), "paths": paths, "checks": plan,
    }
    with receipt_path.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, indent=2)
        handle.write("\n")
    return receipt


def verify_results(verification, receipt, live, candidate):
    require(verification["live_hash"] == receipt["live_hash"]
            and verification["candidate_hash"] == receipt["candidate_hash"],
            "Verification must refer to the exact staged snapshots")
    require(verification["independent"] is True and verification["scope_review"] == "passed",
            "Independent final review and review of the scoped source diff must pass")
    expected = checked_plan(receipt["checks"])
    actual = checked_plan(verification["checks"])
    require(actual.keys() == expected.keys(), "Verification must cover the complete staged check plan")
    evidence_hashes = {}
    for key, result in actual.items():
        planned = expected[key]
        require(result["condition"] == planned["condition"] and result["kind"] == planned["kind"],
                f"Verification conditions differ from the plan for {key}")
        live_status = result["live"]["status"]
        allowed_live = {"regression": {"failed"}, "preserved": {"passed"},
                        "anti-slop": {"passed", "failed"}}[result["kind"]]
        require(live_status in allowed_live and result["candidate"]["status"] == "passed",
                f"Missing verified regression or passing candidate result for {key}")
        sides = ("live", "candidate")
        if result["kind"] == "regression":
            require(result["baseline"]["status"] == "passed", f"Missing earlier passing state for {key}")
            sides = ("baseline", *sides)
        observed = {}
        for side in sides:
            values = result[side]["evidence"]
            require(isinstance(values, list) and values, f"Missing {side} evidence for {key}")
            observed[side] = set()
            for value in values:
                require(Path(value).is_absolute(), f"Evidence paths must be absolute for {key}")
                path = external_file(value, live, candidate)
                content, _, _ = regular_file(path)
                require(content, f"Evidence is empty: {path}")
                evidence_hashes[str(path)] = hashlib.sha256(content).hexdigest()
                observed[side].add(path)
        require(all(first.isdisjoint(second) for first, second in combinations(observed.values(), 2)),
                f"Use separate baseline, live and candidate captures for {key}")
    return evidence_hashes


@contextmanager
def promotion_lock(live):
    # Keep the lock outside the source tree and key it by the live path, not by receipt.
    lock_path = Path(tempfile.gettempdir()) / f"designed-rollback-{digest(str(live))}.lock"
    with os.fdopen(os.open(lock_path, os.O_CREAT | os.O_NOFOLLOW | os.O_RDWR, 0o600), "rb") as handle:
        require(stat.S_ISREG(os.fstat(handle.fileno()).st_mode), "Invalid rollback lock")
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def prepare_replacement(path, content, mode):
    descriptor, temporary = tempfile.mkstemp(prefix=".designed-rollback-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
            os.fchmod(handle.fileno(), mode)
            handle.flush()
            os.fsync(handle.fileno())
        return Path(temporary)
    except OSError:
        Path(temporary).unlink(missing_ok=True)
        raise


def publish(live, paths, before, after, candidate):
    replacements = {}
    backups = {}
    applied = []
    try:
        for name in paths:
            original = scope_file(live, name)
            replacement = scope_file(candidate, name)
            require(fingerprint(*original) == before[name] and fingerprint(*replacement) == after[name],
                    f"Source changed while preparing promotion: {name}")
            backups[name] = prepare_replacement(live / name, *original)
            replacements[name] = prepare_replacement(live / name, *replacement)

        temporary_files = set(backups.values()) | set(replacements.values())
        require(inventory(live, temporary_files) == before,
                "Live source changed while preparing file replacements")
        for name in paths:
            require(fingerprint(*scope_file(live, name)) == before[name],
                    f"Live file changed before replacement: {name}")
            os.replace(replacements[name], live / name)
            applied.append(name)
        require(inventory(live, temporary_files) == after,
                "Live source changed during promotion")
    except (OSError, ValueError, KeyboardInterrupt) as error:
        recovery_errors = []
        for name in reversed(applied):
            try:
                require(fingerprint(*scope_file(live, name)) == after[name],
                        f"Concurrent edit preserved: {name}")
                os.replace(backups[name], live / name)
            except (OSError, ValueError) as recovery_error:
                backup = backups.pop(name)
                recovery_errors.append(f"{recovery_error}. Original file retained at {backup}")
        if recovery_errors:
            raise ValueError(f"Promotion interrupted: {error}. " + " ".join(recovery_errors)) from error
        raise
    finally:
        for temporary in (*backups.values(), *replacements.values()):
            temporary.unlink(missing_ok=True)


def promote(args):
    receipt_path = Path(args.receipt).absolute()
    receipt = read_record(receipt_path)
    require(receipt["version"] == 1 and receipt["status"] == "staged", "Expected a staged receipt")
    live = source_root(receipt["live"])
    candidate = source_root(receipt["candidate"])
    require(disjoint(live, candidate), "Live and candidate trees must be separate")
    external_file(receipt_path, live, candidate)
    verification = read_record(external_file(args.verification, live, candidate))
    evidence_hashes = verify_results(verification, receipt, live, candidate)
    paths = scope_paths(receipt["paths"])
    with promotion_lock(live):
        before, after = source_state(live, candidate, paths)
        require(digest(before) == receipt["live_hash"] and digest(after) == receipt["candidate_hash"],
                "Source changed after staging. Prepare and verify a new candidate")
        publish(live, paths, before, after, candidate)
    return {"status": "promoted", "paths": paths, "live_hash": receipt["candidate_hash"],
            "evidence_hashes": evidence_hashes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    staging = commands.add_parser("stage", help="record a candidate and its matched verification plan")
    for option in ("live", "candidate", "receipt", "plan"):
        staging.add_argument(f"--{option}", required=True)
    staging.add_argument("--paths", nargs="+", required=True, metavar="FILE")
    promotion = commands.add_parser("promote", help="apply verified file replacements")
    promotion.add_argument("--receipt", required=True)
    promotion.add_argument("--verification", required=True)
    args = parser.parse_args()

    try:
        print(json.dumps(stage(args) if args.command == "stage" else promote(args), indent=2))
    except (OSError, ValueError, KeyError, TypeError, KeyboardInterrupt) as error:
        print(json.dumps({"status": "blocked", "error": str(error) or "Interrupted"}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
