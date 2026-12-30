"""Install Designed into a disposable project and check each agent's payload."""

import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "designed"
SKILLS_CLI = "1.12.1"


def payload(directory):
    """Read the distributable skill files, excluding generated local metadata."""
    files = {}
    for path in directory.rglob("*"):
        relative = path.relative_to(directory)
        if path.is_symlink():
            raise ValueError(f"Symlink in the skill payload: {relative}")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError(f"Unsupported item in the skill payload: {relative}")
        if "__pycache__" not in relative.parts and path.suffix != ".pyc" and path.name != ".DS_Store":
            files[relative] = path.read_bytes()
    return files


def main():
    expected = payload(SKILL)
    if Path("SKILL.md") not in expected:
        raise SystemExit("The source skill is missing SKILL.md.")

    with TemporaryDirectory(prefix="designed-install-") as temporary:
        sandbox = Path(temporary).resolve()
        paths = {
            "HOME": sandbox / "home",
            "CODEX_HOME": sandbox / "codex",
            "CLAUDE_CONFIG_DIR": sandbox / "claude",
            "XDG_CACHE_HOME": sandbox / "cache",
            "XDG_CONFIG_HOME": sandbox / "config",
            "XDG_DATA_HOME": sandbox / "data",
            "XDG_STATE_HOME": sandbox / "state",
            "TMPDIR": sandbox / "tmp",
        }
        project = sandbox / "project"
        for directory in (*paths.values(), project):
            directory.mkdir()

        # Keep the executable search path, but exclude inherited agent and npm settings.
        env = {
            "PATH": os.environ["PATH"],
            **{key: str(path) for key, path in paths.items()},
            "CI": "true",
            "DO_NOT_TRACK": "1",
            "DISABLE_TELEMETRY": "1",
            "npm_config_cache": str(sandbox / "npm-cache"),
            "npm_config_userconfig": str(sandbox / "npm-user-config"),
            "npm_config_globalconfig": str(sandbox / "npm-global-config"),
            "npm_config_update_notifier": "false",
            "npm_config_ignore_scripts": "true",
            "npm_config_registry": "https://registry.npmjs.org/",
        }
        subprocess.run(
            ["npx", "--yes", f"skills@{SKILLS_CLI}", "add", str(ROOT), "--skill",
             "designed", "--agent", "codex", "claude-code", "-y"],
            cwd=project, env=env, check=True, timeout=180,
        )
        codex = project / ".agents/skills/designed"
        claude = project / ".claude/skills/designed"
        if codex.is_symlink() or not claude.is_symlink() or claude.resolve() != codex:
            raise SystemExit("Expected a Codex payload and a Claude Code symlink to that payload.")
        for agent, relative_path in (
            ("Codex", ".agents/skills/designed"),
            ("Claude Code", ".claude/skills/designed"),
        ):
            installed = project / relative_path
            if not installed.resolve().is_relative_to(project):
                raise SystemExit(f"{agent} installation points outside the test project.")
            actual = payload(installed)
            if actual != expected:
                missing = expected.keys() - actual.keys()
                extra = actual.keys() - expected.keys()
                changed = {path for path in expected.keys() & actual.keys()
                           if expected[path] != actual[path]}
                raise SystemExit(
                    f"{agent} payload differs from source. "
                    f"Missing {sorted(map(str, missing))}, extra {sorted(map(str, extra))}, "
                    f"changed {sorted(map(str, changed))}."
                )
            print(f"{agent} verified at {relative_path} ({len(actual)} files).")

        for key, directory in paths.items():
            if key != "TMPDIR" and any(directory.rglob("SKILL.md")):
                raise SystemExit(f"Unexpected global skill installation under {key}.")


if __name__ == "__main__":
    main()
