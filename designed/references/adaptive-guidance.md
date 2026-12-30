# Adaptive guidance

Select guidance from the requested workflow, runtime surfaces, components and risks. Use the [preflight](passes.md#preflight) to identify what the task actually exposes. For verification, start with the original condition and canonical rule.

1. List the surface recipes you need. Match the user task and the reachable layouts, rather than treating all controls in a screenshot as equivalent.
2. Run the selector from the target project with the absolute path to the installed skill. Give it the mode, platform and recipe names. For hybrid work, pass `--platform` for each actual layer. Use `--rule` for additional known checks from the routing catalog. For example, add a rule when a consequential transition or a stress condition has no recipe of its own.
3. For Create, Improve and Audit, pass `--motion scroll`, `--motion navigation`, `--motion shared-element` or `--motion cards` when the brief or inventory identifies an applicable [Motion Design](motion.md) pattern. Repeat the option for multiple patterns. The selector includes SCREEN-08 plus the matching motion rules.
4. Read the returned recipes, platform sections and complete selected rule blocks. Each canonical rule prints once even if several inputs select it. Load additional rules mentioned inside a block only when their conditions arise. For audit coverage use the routing catalog and the audit plan to account for all applicable checks. A selector result supplies starting guidance for that plan.
5. When Python is unavailable, open the named recipe sections and the relevant platform section directly. Follow the recipe IDs to their canonical headings. Open the applicable Motion Design rules directly when triggered. Keep the same coverage and verification requirements.

```sh
python3 /absolute/path/to/designed/scripts/select-guidance.py --list
python3 /absolute/path/to/designed/scripts/select-guidance.py \
  --mode create --platform web dashboard table --rule SCREEN-04
```

Audit uses [the selected review mode](../SKILL.md#choose-a-review-mode) and its evidence procedures. For a component with no recipe, select rules directly using the component triggers.

## Select guidance by stage

For Create or Improve, use `--stage designer`, `--stage revision` and `--stage final` for the required [stages](design-stages.md). Use `--stage critic` when an observed visual risk warrants an independent pre-revision review. Pass the same relevant platform, recipes, motion patterns and additional rules.

```sh
python3 /absolute/path/to/designed/scripts/select-guidance.py \
  --mode improve --stage designer --platform web navigation --motion navigation
```

The designer gets recipe build notes and canonical **Do** excerpts. After the first render, follow the [critic decision](design-stages.md#decide-whether-to-involve-a-critic). When it calls for independent review, load the critic's canonical **When** and **Avoid** excerpts in the fresh context. The revision and final stages get recipe state exercises and canonical **Verify** excerpts. The final stage includes the independent matched visual review and Anti-Slop procedure. Each stage includes selected canonical details for narrow layouts, choice controls, measured task placement, action emphasis, frames, and selection cues. The transition procedure supplements stage excerpts when a task’s values, scope, or preview change together. Each stage also includes the selected platform sections. Follow the stage procedure for the evidence to share.

For more detail, run the selection without `--stage` or open the cited rule directly. When Python is unavailable, read the relevant stage and look up the matching fields. Repeat the applicable revision and final checks after corrections. Use [Design Systems](design-systems.md) when defining a system or changing shared behavior.
