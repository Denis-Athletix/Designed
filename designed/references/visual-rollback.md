# Scoped visual rollback

Use this procedure during authorized Create or Improve when the independent final review verifies a visual regression. Start with the matched earlier passing render, the current failing render, and the exact task consequence. Use snapshots from before the visual change, including the user's existing work.

1. Identify the specific visual edit that caused the regression. Copy the current source into a separate local candidate tree. Reverse only that edit. Keep verified improvements, task behavior and user changes, including changes in the same file. Inspect the source diff against the current tree to confirm its scope.
2. Plan the original regression conditions, outcomes and improvements to preserve, and the affected final Anti-Slop checks. Capture matching conditions for each pair. Stage the candidate before verifying it. Leave both source trees stable from staging through promotion. Coordinate access so another process or editor does not write during promotion.
3. Run the candidate from its normal entry. Reproduce the original screen, viewport, theme, task state and representative data. Repeat affected task paths, builds, available automated measurements and Anti-Slop checks. Use separate evidence for the current and candidate snapshots. Give the independent reviewer the matched renders and scoped source diff. Record the reviewer's visual judgments before revealing version identities, then record the scope review.
4. Promote automatically within the original authorization when every planned candidate check passes and the helper accepts the receipt. Run the relevant final checks against the promoted source, report what was reverted, and identify the improvements that were retained. If the candidate fails or evidence is missing, leave the current source in place. If source changed, prepare a fresh isolated candidate and repeat the matched verification. Report any remaining blocker.

Use a selective revision when safely reversing a single visual change would require structural changes or would undo user work. For design artifacts outside the helper's supported file scope, use an isolated version of the design with the same comparison and preservation checks.

## Stage a file-based candidate

The helper runs on macOS and Linux with Python 3.10 or later. Use canonical local paths without symlinks. Keep review records and captures outside the two source directories. Use an isolated candidate with the same source contents except for the scoped visual change. The snapshot includes regular files and their modes. It skips Git metadata and directories named `node_modules` or `__pycache__`. Use equivalent dependencies and configuration when running both versions.

Automatic promotion supports content edits to existing regular files with one link and identical modes. For files with shared or unsupported metadata, use the supported versioning workflow for the artifact. Review any user changes that share a file with the rollback before promotion.

Provide a JSON plan with a `checks` array. Each item has a unique `id`, a `kind` of `regression`, `preserved` or `anti-slop`, and a `condition` object with nonempty strings for `screen`, `viewport`, `theme`, `state` and `data`. Include at least one check of each kind and cover every affected condition. Use `preserved` for passing task behavior and unrelated verified improvements.

```sh
python3 /absolute/path/to/designed/scripts/visual-rollback.py stage \
  --live /absolute/path/to/current --candidate /absolute/path/to/candidate \
  --receipt /absolute/path/to/review/receipt.json --plan /absolute/path/to/review/plan.json \
  --paths src/components/result.css
```

Retain the two source hashes from the receipt. The helper checks that exactly the declared paths differ and records the plan. Staging leaves the source trees untouched.

## Verify and promote

In the verification JSON, copy `live_hash` and `candidate_hash` from the receipt. Use `independent: true` only after a fresh reviewer completes the independent review. Use `scope_review: "passed"` when the scoped source diff preserves unrelated changes. These values record reviewer decisions. The helper validates the record and file hashes, while the reviewer judges the renders and source diff.

Repeat the planned `checks` with identical IDs, kinds and conditions. Add `live` and `candidate` objects to each check. A regression also needs a `baseline` object for the earlier passing state. Each result object has a `status` and an `evidence` array. List nonempty capture or report files using absolute paths. Include the rendered captures and applicable runtime or measurement evidence. Use separate evidence files for each side of a check.

| Check kind | Baseline status | Live status | Candidate status |
|---|---|---|---|
| `regression` | `passed` | `failed` | `passed` |
| `preserved` | Omit | `passed` | `passed` |
| `anti-slop` | Omit | `passed` or `failed` | `passed` |

```sh
python3 /absolute/path/to/designed/scripts/visual-rollback.py promote \
  --receipt /absolute/path/to/review/receipt.json \
  --verification /absolute/path/to/review/verification.json
```

Promotion verifies the record and rehashes both source trees before applying the file replacements. It uses a local lock to serialize helper invocations for the same live path and checks the delivered file contents. If a write fails after an earlier replacement, it restores earlier files whose contents still match the applied candidate. If a concurrent edit blocks restoration, the helper preserves the edit and reports where it retained the original file. Use the `promoted` response as evidence of file promotion and retain the separate independent review and runtime results.
