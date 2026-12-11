---
name: update-conf-py
description: >
  Applies upstream canonical/sphinx-stack conf.py changes to this repository's
  templated template/docs/conf.py.jinja. Consumes the deterministic JSON report
  produced by scripts/analyze_conf_diff.py, applies high-confidence changes
  mechanically, makes judgment calls for flagged changes, respects intentional
  divergences, checks ripple effects, and writes a PR summary.
  WHEN: sphinx-stack released a new version, update conf.py.jinja from upstream,
  apply analyze_conf_diff.py report, reconcile template conf.py with sphinx-stack,
  handle conf.py sync PR.
license: Apache-2.0
metadata:
  author: Canonical/platform-engineering
  summary: Apply upstream sphinx-stack conf.py changes to the templated conf.py.jinja
  version: "1.1.0"
  tags:
    - canonical
    - platform-engineering
    - documentation
    - sphinx
    - sphinx-stack
    - conf.py
---

# Update conf.py.jinja from sphinx-stack

Deterministic first. The `scripts/analyze_conf_diff.py` script has already done
the fetching, AST diffing, divergence resolution, and ripple checks. Your job is
to apply its report to `template/docs/conf.py.jinja` and exercise judgment only
where the report asks for it.

## Description

This skill runs after `scripts/analyze_conf_diff.py` produces a JSON analysis
report comparing two upstream `canonical/sphinx-stack` `conf.py` versions. It is
invoked from the `analyze-conf-py` job in
[`.github/workflows/sphinx-stack-sync.yml`](../../workflows/sphinx-stack-sync.yml)
after the verbatim-sync PR has been created.

You **propose** changes; a human **reviews and merges**. Never assume your edits
are final.

## Inputs

| Input | Source | Description |
|---|---|---|
| Analysis report | `analysis.json` from `analyze_conf_diff.py` | Structured list of upstream changes |
| Template | [`template/docs/conf.py.jinja`](../../../template/docs/conf.py.jinja) | The file you edit |
| Section map | [`scripts/conf_section_map.json`](../../../scripts/conf_section_map.json) | Where each config key lives in the template |
| Divergence manifest | [`scripts/conf_divergences.json`](../../../scripts/conf_divergences.json) | Intentional differences from upstream |

## Report structure

The report has three top-level keys:

- `summary` — counts (`total_changes`, `actionable`, `skipped`, `auto_applicable`, `needs_llm_judgment`) plus `old_version` / `new_version`.
- `changes` — the actionable changes you must apply.
- `skipped_changes` — changes suppressed by the divergence manifest. **Do not apply these.** List them in the PR summary for human awareness only.

Each change object carries: `type`, `key`, value fields (`added`/`removed`/`old_value`/`new_value`/`changed`), `jinja_location`, optional `ripple_checks`, optional `divergence`, `confidence`, `suggested_action`, and `needs_llm`.

## How this skill is run

This skill normally runs **unattended**, inside the `analyze-conf-py` job of
[`sphinx-stack-sync.yml`](../../workflows/sphinx-stack-sync.yml), as
`copilot -p --no-ask-user`. Three consequences follow:

- **Nobody can answer a prompt.** The job runs with `--allow-tool='read,write'`
  only, so no shell command is permitted. A tool call that would ask for
  approval is denied outright. That is expected, not a failure to route around.
- **You do not build or test.** CI validates your changes: the `test` workflow
  runs `lint`, `unit`, and `tests/test_build.sh` in both the `minimal` and `full`
  scenarios on the sync pull request. Record anything you could not verify under
  **Requires human decision** and let CI be the gate.
- **You do not commit.** The workflow publishes your edits as a verified commit
  through the GitHub API after the run. Writing to tracked files is enough.

## Procedure

### Step 1: Triage

Split `changes` into two buckets:

- `needs_llm: false` → apply mechanically per `suggested_action` (Step 2).
- `needs_llm: true` → apply with judgment (Step 3).

Process `skipped_changes` only by summarizing them; never edit the template for them.

### Step 2: Apply mechanical changes

Use `jinja_location.line_anchor` to find the target in `template/docs/conf.py.jinja`, then apply `suggested_action`:

| `suggested_action` | How to apply |
|---|---|
| `append_to_list` | Add each item in `added` to the list at the anchor. Preserve existing ordering and any `preserve_entries` in place. |
| `remove_from_list` | Remove each item in `removed` from the list at the anchor. Never remove an item listed in `preserve_entries`. |
| `update_value` | Replace the literal value at the anchor with `new_value`. For a `copier_variable` location, do **not** hardcode the value — update the `default` in [`copier.yml`](../../../copier.yml) instead (see ripple checks). |
| `add_import` | Add the import near the top of the file with the other imports. |
| `review_removal` | Do not delete outright. Treat as `needs_llm` and reason about intent (Step 3). |

### Step 3: Apply judgment changes

For `needs_llm: true` changes:

- **`new_assignment`** — Decide placement and templating:
  - Does this value vary per downstream project? If yes, it likely belongs as a **new Copier variable** in `copier.yml` plus a `{{ ... }}` reference. Flag this prominently in the PR summary — adding a Copier variable changes the questionnaire for every downstream repo and warrants explicit human sign-off.
  - If it is universal, add it verbatim to the section named in `jinja_location.section` (or a sensible new section).
- **`dict_entry_changed`** on `html_context` — Map added/changed keys through `conf_section_map.json`'s `html_context.copier_mapping`. Keys in the mapping become Copier-templated entries; unmapped keys are added as literals. Never touch keys that back existing Copier variables.
- **`extensions` additions with `ripple_checks.extensions_missing_from_requirements`** — The extension has no matching line in `requirements.txt`. Add the extension to the template's `extensions` list AND add the correct pip package to `template/docs/requirements.txt` (the module name is not always the pip name, e.g. `sphinx_tabs.tabs` → `sphinx-tabs`).
- **`jinja_location: null`** — The script could not place the change. Read the template, decide the correct section, and place it. If you add a section map entry so future syncs place this key automatically, flag the map edit (Step 5). If genuinely unclear, leave it out and flag it for the human.

### Step 4: Honor divergences

Never override `conf_divergences.json`. In particular:

- `ogp_site_url`, `html_baseurl`, `version`, `sitemap_filename`, `html_title`, `html_context` — leave the template's version untouched even if upstream changed them (these appear in `skipped_changes`).
- `html_js_files` — preserve `js/overwrite_links.js` while accepting upstream additions.
- `slug`, `html_static_path` — keep active/uncommented even though upstream comments them out.

If you add a **new** intentional divergence while resolving a change, record it in `conf_divergences.json` in the same PR so future syncs respect it.

### Step 5: Check ripple effects

For every applied change, verify the coupled files:

| Change | Coupled file to check |
|---|---|
| Extension added/removed | `template/docs/requirements.txt` |
| `copier_variable` default changed | `copier.yml` `default:` |
| New config key that could vary per project | `copier.yml` (new variable?) and `scripts/extract_conf_values.py` `uncovered_targets` |
| New list/section referenced by onboarding | `skills/onboard-existing-docs/references/phase-6-reapply-customizations.md` |
| Config key with no section map entry, or one whose `line_anchor` no longer matches | `scripts/conf_section_map.json` (add or correct the entry, then flag it) |

### Step 6: Self-check what you can

You have no shell access, so you cannot run the template build. Instead, re-read
each file you edited and confirm:

- The template still parses as valid Jinja and the edited sections keep their
  original indentation and trailing commas.
- No `preserve_entries` were dropped and nothing from `skipped_changes` was
  applied.
- Every coupled file from the Step 5 table that needed a change was changed.

The build itself is validated by CI (`tests/test_build.sh full` and `minimal` on
the sync PR). If you are unsure whether an edit produces valid output — a
restructured list, a new conditional, a changed import — say so explicitly under
**Requires human decision** rather than guessing. Do **not** try to run the
build, and never edit the test harness to make something runnable.

### Step 7: Write the PR summary

Write this Markdown to `/tmp/agent-summary.md`. The workflow inserts it into a
single marked section of the sync PR body, so do not address the reader as
though you were posting a comment. Use this structure:

```markdown
## 🤖 conf.py.jinja analysis for sphinx-stack {new_version}

Compared upstream conf.py: {old_version} → {new_version}

### Applied automatically
| Change | Location | Action |
|---|---|---|
| ... | ... | ... |

### Applied with judgment (please review closely)
| Change | Decision | Rationale |
|---|---|---|
| ... | ... | ... |

### Skipped (intentional divergences)
| Change | Divergence rule |
|---|---|
| ... | ... |

### Requires human decision
- [ ] {e.g. "New config X could be a Copier variable — confirm before merge"}
```

## Guardrails

- You propose; the human disposes. Write to the sync PR branch, never merge.
- Prefer leaving a change for human review over guessing when `jinja_location` is null and intent is unclear.
- Never remove `preserve_entries` or edit anything in `skipped_changes`.
- Never hardcode a value where the template uses a Copier variable or Jinja conditional.
- **Never modify the test harness or CI configuration** — `tests/`, `tox.ini`,
  `.github/workflows/`, or `copier.yml`'s test-only questions — to make a command
  succeed or to get past a permission denial. The workflow rejects any change
  outside `template/`, `copier.yml`, `scripts/conf_divergences.json`,
  `scripts/conf_section_map.json`, `scripts/extract_conf_values.py`, and
  `skills/onboard-existing-docs/`, and the whole commit is then discarded.
- **Any edit to `scripts/conf_section_map.json` must be called out** under
  **Requires human decision**, naming the keys you added or corrected. The map is
  what every future sync uses to place changes, so a wrong entry silently
  misplaces later work. A `line_anchor` may match more than one line only when
  every matching line belongs to that same key (an `{% if %}`/`{% else %}`
  fallback pair does); it must never match zero lines or a line owned by another
  key, and `analyze_conf_diff.py` reports the match count as
  `line_anchor_matches` so you can see when several lines need the edit.
- **Never work around a denied permission.** If you are denied a tool, stop and
  report what you needed and why. A workaround is a silent failure the reviewer
  cannot see.
- Only write files that this skill requires. Speculative or unrelated edits
  enlarge the diff the reviewer has to trust.
