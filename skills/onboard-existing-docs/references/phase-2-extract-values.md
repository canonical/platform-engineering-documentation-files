---
name: phase-2-extract-values
description: "Phase 2 of the onboard-existing-docs skill. Extracts project-specific values from the downstream conf.py and maps them to Copier variables."
---

# Phase 2: Extract Project-Specific Values

**Prerequisites:** Phase 1 (`phase-1-audit`) must be complete. You should already have the `overlapping_files` list.

---

## Instructions

### Step 1: Run the extraction script

Run the automated extraction script to parse the downstream `docs/conf.py`:

```bash
python3 scripts/extract_conf_values.py docs/conf.py
```

This outputs a JSON object with two keys:

- `copier_values` — Copier variable → extracted value (for `extracted_values`)
- `template_uncovered` — config NOT covered by the template (for `template_uncovered_values`)

If the script cannot be run (e.g., the downstream repo doesn't have Python available), proceed with manual extraction in Step 2.

### Step 1a: Extract domain redirect values from `overwrite_links.js`

`overwrite_links.js` may live in either the new `_dev/` layout or the legacy
`.sphinx/` layout. Check both locations:

```bash
# Check new layout first, then legacy
for path in docs/_static/js/overwrite_links.js docs/.sphinx/_static/js/overwrite_links.js; do
  if test -f "$path"; then
    grep -oP "const oldDomain = '\\K[^']+" "$path" 2>/dev/null || echo ""
    grep -oP "const newDomain = '\\K[^']+" "$path" 2>/dev/null || echo ""
    break
  fi
done
```

Map the results to `extracted_values`:
- `old_domain` — the extracted `oldDomain` value (empty string if not found)
- `new_domain` — the extracted `newDomain` value (empty string if not found)

If neither file exists or the grep returns empty, leave both as empty
strings (the Copier defaults).

### Step 2: Manual extraction (fallback)

If the script is unavailable, manually read `docs/conf.py` and extract each value. Map to the corresponding Copier question variable:

| In existing `conf.py` | Copier variable | Notes |
|---|---|---|
| `project = "..."` | `project` | |
| `author = "..."` | `author` | |
| `copyright = ...` | (not a direct variable) | Template uses `datetime.date.today().year` |
| `ogp_image = "..."` | `ogp_image` | |
| `html_favicon = "..."` | `html_favicon` | May be absent |
| `html_context["product_page"]` | `product_page` | Documentation home URL without `https://`; links the header project name |
| `html_context["link1_name"]` | `link1_name` | Optional first additional header link name |
| `html_context["link1_URL"]` | `link1_URL` | Optional first additional header link URL |
| `html_context["link2_name"]` | `link2_name` | Optional second additional header link name |
| `html_context["link2_URL"]` | `link2_URL` | Optional second additional header link URL |
| `html_context["mattermost"]` | `mattermost` | |
| `html_context["matrix"]` | `matrix` | |
| `html_context["github_url"]` | `github_url` | |
| `html_context["repo_branch"]` | `repo_default_branch` | Older repos use `repo_default_branch` or `github_version` |
| `html_context["repo_folder"]` | `repo_folder` | |
| `slug = "..."` | `rtd_slug` | URL path segment; absent in some repos, fall back to Step 4 |
| `overwrite_links.js`: `const oldDomain = '...'` | `old_domain` | Old RTD domain to redirect from |
| `overwrite_links.js`: `const newDomain = '...'` | `new_domain` | New canonical.com domain path |

### Step 3: Identify values NOT covered by the template

The extraction script's `template_uncovered` output already captures most non-Copier config. Review it and supplement with manual inspection for any additional values.

Common non-Copier config to look for:
- Custom Sphinx `extensions = [...]` entries beyond what the template provides
- `intersphinx_mapping` for cross-referencing external docs
- `rst_prolog` with custom substitutions (e.g., `|charm|`)
- `rst_epilog` with `.. include::` directives (e.g., `reuse/links.txt`)
- `myst_substitutions` loaded from YAML (e.g., `reuse/substitutions.yaml`)
- `redirects = {...}` (legacy `sphinx_reredirects` dict) — modernize to `rediraffe_redirects` in Phase 6
- `discourse_prefix` workaround for canonical-sphinx issue #34
- `exclude_patterns`, `html_css_files`, `html_js_files`
- `html_static_path`, `templates_path`
- `linkcheck_retries`, `linkcheck_timeout`
- `sitemap_filename`
- Extra `html_context` keys not covered by Copier variables
- Custom `html_theme_options`

These will be re-applied in Phase 6.

**Important — values the template intentionally replaces:**

- **`ogp_site_url` / `html_baseurl`**: The template replaces hardcoded URLs with `os.environ.get("READTHEDOCS_CANONICAL_URL", "/")`. Do **not** preserve the original hardcoded values — the template's environment-variable-based lookup is the intended pattern.
- **`version` variable**: The template removes the `version = f"{os.environ.get('READTHEDOCS_VERSION', 'local')}"` pattern. If the downstream project uses `version` for purposes beyond `ogp_site_url`/`html_baseurl`, flag it as a customization to re-apply.

### Step 4: Extract RTD slug (if applicable)

Extract the `rtd_slug` Copier variable. **`rtd_slug` is the URL path segment used
to build the canonical docs URL, not necessarily the Read the Docs project slug.**
The template renders it as `https://canonical.com/{{ rtd_slug }}/{version}/`, so it
must match the path in the existing `html_baseurl` / `ogp_site_url`, not the RTD
dashboard project name.

To find the right value, use this deterministic hierarchy:

1. **Primary — `slug` from `conf.py`**: The extraction script (Step 1) now
   captures the top-level `slug = "..."` variable as part of `copier_values`.
   This is the canonical definition of the slug. If the script returned a `slug`
   value, use it directly as `rtd_slug`.

2. **Fallback — `newDomain` from `overwrite_links.js`**: If `slug` is absent
   from `conf.py`, derive `rtd_slug` from the `newDomain` value extracted in
   Step 1a — take the path segment after the host (e.g.
   `canonical.com/juju/docs/haproxy-charm` → `rtd_slug = "juju/docs/haproxy-charm"`).

The RTD *project* slug (e.g. `canonical-haproxy-juju-charm`, often visible in
`old_domain`) is **not** the correct value — do not use it unless it
matches the canonical URL path.

### Step 5: Confirm values with the user

Present the extracted values to the user using the question bank (see [`question-bank.md`](question-bank.md), Section "Confirm Extracted Values"). Ask them to confirm or correct each one before proceeding.

Do not proceed to Phase 3 until the user has confirmed all values.

### Hand-off to Phase 3

Carry forward:
- `extracted_values` — dict of Copier variable → confirmed value
- `template_uncovered_values` — list of custom config not covered by the template
- `overlapping_files` — from Phase 1
- `content_files` — from Phase 1
- `release_notes_overrides` — from Phase 1
- `header_override` — from Phase 1