# Synchronization semantics

## Compare

Read-only. Emits structured diffs: `enabled_state`, `remote_value`, `targeting`, `missing_*`, `variant`.

Use `--features` for exact names or `--match checkout` for substring selection. Always present the resolved feature list before planning.

## Promote

Copies **default** enabled state and scalar remote values from source → destination for selected features only.

Does **not** copy project-level segment rule trees, identity overrides, multivariate allocations, or dependencies.

**v0.2:** With explicit `--sync-segment <name>` (or plan options), FlagSync can promote **one environment-level segment override** per request via `flag update --segment` (rules fingerprint is read-only).

## Preserve

When targeting differs and no `--sync-segment` is requested, FlagSync lists preserved overrides with a warning that effective evaluation may still differ despite matching defaults.

## Drift vs Git

MVP does not scan Git. Users may combine `flagsmith environment document` output with repo config in a follow-up workflow (P2).