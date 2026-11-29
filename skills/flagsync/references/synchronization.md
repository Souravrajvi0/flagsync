# Synchronization semantics

## Compare

Read-only. Emits structured diffs: `enabled_state`, `remote_value`, `targeting`, `missing_*`, `variant`.

Use `--features` for exact names or `--match checkout` for substring selection. Always present the resolved feature list before planning.

## Promote

Copies **default** enabled state and scalar remote values from source → destination for selected features only.

Does **not** copy segment rules, identity overrides, multivariate allocations, or dependencies unless a future verified module enables it.

## Preserve

When `segment_overrides` counts differ, FlagSync lists the feature under `preserved` with a warning that effective evaluation may still differ.

## Drift vs Git

MVP does not scan Git. Users may combine `flagsmith environment document` output with repo config in a follow-up workflow (P2).