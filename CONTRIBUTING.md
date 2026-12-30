# Contributing to Designed

Keep the installed skill self-contained. Write the rules, examples and proposed interface copy in English. Use fictional records and original assets. Remove names, private screenshots, credentials, local paths and customer data before sharing evidence.

## Propose a rule

1. Describe the task, trigger, observed problem and user impact. Explain the proposed change and a way to check it.
2. Search [the rulebooks](designed/references/) by behavior and outcome. A new platform or component name alone does not justify another rule.
3. Extend an existing rule when the fix is the same. Preserve its ID and record exceptions. For a distinct decision, use the next available ID in the relevant family.
4. Write a short heading and the four fields below. Keep the rule independent of any particular product or creator. Keep source links and attributions out of the skill.
5. Try a failing example, a passing example and a boundary case. For example, a divider between unrelated actions may aid scanning even if a second outline around those same actions adds clutter.
6. Map any new Anti-Slop signal to its canonical rule. Add the smallest useful regression case for a changed measurement. Update counts and the unreleased changelog if coverage changes.

```md
### FAMILY-01 — Short decision title

- **When** — Describe the task and trigger.
- **Avoid** — Identify a visible or reproducible failure.
- **Do** — Give an actionable alternative and its limits.
- **Verify** — Specify the state, action and expected outcome.
```

## Run local checks

Run these commands from the repository root. Use Python 3.10 or later and Node.js 22.20.0 or later with npm. The structural validator uses the Python standard library.

```sh
python3 scripts/validate.py
python3 scripts/smoke-install.py
```

After changing files under `designed/`, run `python3 scripts/validate.py --write-manifest` and include the refreshed manifest with the change. Default validation checks that the manifest matches the payload.

When adding a component recipe, give it one heading, a build path, state exercises and a line of canonical rule IDs. Run `python3 designed/scripts/select-guidance.py --list` and inspect a selection that combines the new recipe with a related surface. Check that the output contains each shared rule once.

After changing [design stages](designed/references/design-stages.md), check all four `--stage` selections. For workflow changes, check a clear path that skips the critic and an observed issue that warrants critique. Both paths require revision and independent final review. For rollback changes, exercise a verified promotion and blocked cases for missing evidence, mismatched conditions or source drift. Update the canonical source when a design check needs to change.

For changes to hierarchy checks, compare renders at a matched width, theme, and task state. Include a case where a secondary cue has a clear purpose. For independent comparison, record each first read using neutral variant labels before revealing which version produced the render.

The installation check uses npm to fetch the pinned skills CLI. It installs the current repository in a temporary project with an isolated home and compares the installed files for Codex and Claude Code. It does not run an AI model.

For updater changes, use a checkout with the D24 release commit in its local Git history. Run the offline upgrade regression. It checks an installed copy, a Git checkout, and preservation of local edits.

```sh
PYTHONDONTWRITEBYTECODE=1 \
  DESIGNED_TEST_D24_REF=a340e5226881d786113a43a1459dae3c90cfba36 \
  python3 -m unittest discover -s tests -p test_update.py -v
```

For measurement tests, set up a virtual environment and install development dependencies.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
npm ci
npx playwright install chromium
python3 -m unittest discover -s tests -v
```

On a fresh Linux host, use `npx playwright install --with-deps chromium` if system libraries are missing. Set `DESIGNED_CHROMIUM_EXECUTABLE` to a compatible local browser when needed.

macOS geometry tests require Swift and may skip when Accessibility access is unavailable. The iOS integration test installs and removes a fixture app. Set `DESIGNED_TEST_UDID` only for an authorized, booted test simulator. Set `DESIGNED_TEST_AXE` if the AXe executable is outside the search path. See [Measurements](designed/references/measurements.md).

## Review a change

Include the original failure, changed behavior, tested states, verification results and known gaps. For visible changes, compare before and after at the same viewport, theme and content. Check that acceptable cases stay unchanged. For a new prompt or workflow, try it in a fresh session and distinguish observed behavior from expected results.

Before a release, run the checks from a clean copy. Confirm that the root and installed MIT licenses match. Keep release dates and tags pending until publication.
