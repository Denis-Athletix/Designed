"""Refresh the installed Designed skill from its public upstream main branch."""

import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
from contextlib import contextmanager

UPSTREAM = "https://github.com/Denis-Athletix/Designed.git"
MAIN = "refs/heads/main"
ORIGINS = {
    f"{base}{suffix}"
    for base in ("https://github.com/Denis-Athletix/Designed", "git@github.com:Denis-Athletix/Designed")
    for suffix in ("", ".git")
}
REQUIRED = {"SKILL.md", "scripts/update.py"}
MANIFEST = "manifest.json"
SHA = re.compile(r"[0-9a-f]{40}")
MAX_FILE_SIZE = 8 * 1024 * 1024
MAX_PAYLOAD_SIZE = 32 * 1024 * 1024
MAX_FILES = 512


class GitError(Exception):
    def __init__(self, code=None):
        self.code = code


class SkipUpdate(Exception):
    pass


def result(status, reason):
    return {"status": status, "reason": reason}


def git(directory, *arguments, binary=False):
    """Run Git without inherited repository overrides or interactive credentials."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_TERMINAL_PROMPT="0",
        GIT_LFS_SKIP_SMUDGE="1",
    )
    command = [
        "git", "-c", "core.fsmonitor=false", "-c", f"core.hooksPath={os.devnull}",
        "-c", f"core.attributesFile={os.devnull}",
        "-c", "credential.helper=", "-c", "core.askPass=",
        "-c", "http.sslVerify=true", "-c", "http.followRedirects=false",
        "-c", "protocol.allow=never",
        "-c", "protocol.https.allow=always", "-c", "gc.auto=0",
    ]
    if UPSTREAM.startswith("file://"):
        command.extend(("-c", "protocol.file.allow=always"))
    try:
        completed = subprocess.run(
            [*command, *arguments], cwd=directory, env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False, timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise GitError() from None
    if completed.returncode:
        raise GitError(completed.returncode)
    return completed.stdout if binary else completed.stdout.decode("utf-8", "replace").strip()


def checked_head(directory):
    line = git(directory, "ls-remote", "--exit-code", UPSTREAM, MAIN)
    head, separator, ref = line.partition("\t")
    if not separator or ref != MAIN or not SHA.fullmatch(head):
        raise SkipUpdate("unexpected-upstream-head")
    return head


def fetch_head(directory, head, *, shallow=False):
    args = ["fetch", "--no-tags", "--no-recurse-submodules", "--no-write-commit-graph"]
    if shallow:
        args.append("--depth=1")
    git(directory, *args, UPSTREAM, MAIN)
    if git(directory, "rev-parse", "--verify", "FETCH_HEAD") != head:
        raise SkipUpdate("upstream-changed-during-fetch")


def require_checkout(root):
    if Path(git(root, "rev-parse", "--show-toplevel")).resolve() != root:
        raise SkipUpdate("unrecognized-checkout")
    try:
        origin = git(root, "config", "--get", "remote.origin.url")
    except GitError as error:
        if error.code != 1:
            raise
        origin = None
    if origin not in ORIGINS:
        raise SkipUpdate("unrecognized-checkout")
    if git(root, "rev-parse", "--symbolic-full-name", "HEAD") != MAIN:
        raise SkipUpdate("checkout-not-on-main")
    # Automatic updates use the fixed upstream and skip external content filters.
    try:
        unsafe_config = r"^(filter\..*\.(clean|smudge|process)|url\..*\.insteadof|merge\.verifysignatures)$"
        git(root, "config", "--name-only", "--get-regexp", unsafe_config)
    except GitError as error:
        if error.code != 1:
            raise
    else:
        raise SkipUpdate("checkout-has-custom-git-safety-settings")
    paths = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply", "sequencer")
    git_dir = Path(git(root, "rev-parse", "--absolute-git-dir"))
    if any((git_dir / name).exists() for name in paths):
        raise SkipUpdate("checkout-operation-in-progress")
    if git(root, "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"):
        raise SkipUpdate("checkout-has-local-changes")
    return git(root, "rev-parse", "--verify", "HEAD")


def update_checkout(root, head):
    local = require_checkout(root)
    if local == head:
        return result("current", "upstream-commit-already-installed")
    fetch_head(root, head)
    try:
        git(root, "merge-base", "--is-ancestor", local, head)
    except GitError as error:
        if error.code == 1:
            raise SkipUpdate("checkout-cannot-fast-forward") from None
        raise
    with tempfile.TemporaryDirectory(prefix="designed-checkout-") as folder:
        staged = stage_archive(root, head, Path(folder))
        manifest_digest(staged, "upstream-payload-invalid")
    if require_checkout(root) != local:
        raise SkipUpdate("checkout-changed-during-update")
    try:
        git(root, "merge", "--ff-only", "--no-edit", "--no-overwrite-ignore", head)
    except GitError:
        raise SkipUpdate("checkout-could-not-fast-forward") from None
    return result("updated", "checkout-fast-forwarded")


def json_pairs(pairs):
    entries = dict(pairs)
    if len(entries) != len(pairs):
        raise ValueError("Duplicate manifest entry")
    return entries


def tree_files(payload):
    """Hash only regular payload files. Symlinks and extra directory entries fail verification."""
    entries = {}
    directories = set()
    expected_dirs = {payload}
    count = total = 0
    pending = [payload]
    while pending:
        for path in pending.pop().iterdir():
            kind = path.lstat()
            count += 1
            if count > MAX_FILES:
                raise ValueError("Payload is oversized")
            if stat.S_ISDIR(kind.st_mode):
                if path.name != "__pycache__":
                    directories.add(path)
                    pending.append(path)
                continue
            relative = path.relative_to(payload).as_posix()
            if not stat.S_ISREG(kind.st_mode) or kind.st_size > MAX_FILE_SIZE:
                raise ValueError("Unsupported payload entry")
            total += kind.st_size
            if total > MAX_PAYLOAD_SIZE:
                raise ValueError("Payload is oversized")
            if relative != MANIFEST and path.name != ".DS_Store":
                entries[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
                expected_dirs.update(path.parents)
    if directories - expected_dirs:
        raise ValueError("Unexpected directory")
    return entries


def manifest_digest(payload, failure):
    try:
        files = tree_files(payload)
        manifest = (payload / MANIFEST).read_bytes()
        expected = json.loads(manifest, object_pairs_hook=json_pairs)
        if not REQUIRED <= files.keys() or files != expected:
            raise ValueError("Files do not match manifest")
        return hashlib.sha256(manifest).hexdigest()
    except (OSError, ValueError, RecursionError):
        raise SkipUpdate(failure) from None


@contextmanager
def locked_payload(payload):
    """Keep the lock outside the package directory, including across upgrades."""
    configured_cache = Path(os.environ["XDG_CACHE_HOME"]) if os.environ.get("XDG_CACHE_HOME") else None
    cache = configured_cache if configured_cache and configured_cache.is_absolute() else Path.home() / ".cache"
    directory = cache / "designed"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    key = hashlib.sha256(os.fsencode(payload)).hexdigest()
    lock = directory / f"{key}.update-lock"
    if lock.is_symlink():
        raise SkipUpdate("update-lock-unavailable")
    fd = os.open(lock, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "r+b") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise SkipUpdate("update-lock-unavailable")
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SkipUpdate("another-update-in-progress") from None
        yield handle


def stage_archive(repository, head, staging):
    archive = git(repository, "archive", "--format=tar", head, "designed/", binary=True)
    if len(archive) > MAX_PAYLOAD_SIZE + MAX_FILES * 1024:
        raise SkipUpdate("upstream-payload-too-large")
    try:
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as bundle:
            count = 0
            for member in bundle:
                count += 1
                name = PurePosixPath(member.name)
                if (count > MAX_FILES or name.is_absolute() or ".." in name.parts or
                        not name.parts or name.parts[0] != "designed" or
                        "\\" in member.name or ":" in member.name):
                    raise ValueError("Unexpected path")
                target = staging.joinpath(*name.parts)
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                elif member.isreg() and 0 <= member.size <= MAX_FILE_SIZE:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with bundle.extractfile(member) as source, target.open("xb") as destination:
                        shutil.copyfileobj(source, destination)
                    if member.mode & stat.S_IXUSR:
                        target.chmod(0o755)
                else:
                    raise ValueError("Unexpected archive entry")
    except (OSError, ValueError, tarfile.TarError):
        raise SkipUpdate("upstream-payload-invalid") from None
    return staging / "designed"


def replace_payload(staged, payload):
    # Reserve the previous payload until the new package is safely in place.
    backup = Path(tempfile.mkdtemp(prefix=f".{payload.name}-backup-", dir=payload.parent))
    previous = backup / "previous"
    preserve_backup = False
    try:
        os.replace(payload, previous)
        try:
            os.replace(staged, payload)
        except BaseException:
            try:
                os.replace(previous, payload)
            except OSError:
                preserve_backup = True
                raise SkipUpdate("restore-from-sibling-backup") from None
            raise
    finally:
        if not preserve_backup:
            shutil.rmtree(backup, ignore_errors=True)


def remember(handle, head, digest):
    try:
        handle.seek(0)
        handle.write(f"{head} {digest}\n".encode("ascii"))
        handle.truncate()
        handle.flush()
    except OSError:
        # The cache is optional. The installed payload is already verified.
        pass


def update_copy(payload, head, handle):
    digest = manifest_digest(payload, "installed-payload-changed-or-missing-manifest")
    if handle.read(128) == f"{head} {digest}\n".encode("ascii"):
        return result("current", "upstream-commit-already-installed")
    with tempfile.TemporaryDirectory(prefix="designed-download-") as downloaded:
        repository = Path(downloaded)
        git(repository, "init", "--quiet")
        fetch_head(repository, head, shallow=True)
        with tempfile.TemporaryDirectory(prefix=f".{payload.name}-stage-", dir=payload.parent) as folder:
            staged = stage_archive(repository, head, Path(folder))
            replacement = manifest_digest(staged, "upstream-payload-invalid")
            if manifest_digest(payload, "installed-payload-changed-during-update") != digest:
                raise SkipUpdate("installed-payload-changed-during-update")
            if replacement == digest:
                remember(handle, head, digest)
                return result("current", "upstream-payload-already-installed")
            replace_payload(staged, payload)
    remember(handle, head, replacement)
    return result("updated", "installed-payload-replaced")


def update(payload):
    """Return a bounded, redacted status. The audit can use its local payload on failure."""
    try:
        payload = payload.resolve(strict=True)
        with tempfile.TemporaryDirectory(prefix="designed-upstream-") as directory:
            head = checked_head(Path(directory))
        checkout = payload.parent
        if (checkout / ".git").exists():
            if payload.name != "designed":
                raise SkipUpdate("unrecognized-checkout")
            return update_checkout(checkout, head)
        with locked_payload(payload) as handle:
            return update_copy(payload, head, handle)
    except SkipUpdate as error:
        return result("skipped", str(error))
    except GitError:
        return result("offline", "git-command-failed")
    except OSError:
        return result("skipped", "filesystem-operation-failed")


def main():
    print(json.dumps(update(Path(__file__).resolve().parents[1])))


if __name__ == "__main__":
    main()
