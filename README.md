# Platform Engineering documentation files

Central management and maintenance solution for common files in Platform Engineering documentation sets.

This repository is a [Copier](https://copier.readthedocs.io/) template that provides a
standardized Sphinx documentation scaffold for downstream Platform Engineering
repositories. Downstream repositories use Copier to generate and later update their
documentation tooling from this single source of truth.

Documentation is available in the [`docs/`](docs/index.md) directory,
organized around the [Diátaxis](https://diataxis.fr/) framework.

## What's included

| Area | Files | Type |
|------|-------|------|
| Sphinx configuration | `docs/conf.py` | Templated per project |
| URL domain configuration | `docs/_static/js/overwrite_links.js` | Templated per project |
| Build tooling | `docs/Makefile`, `docs/requirements.txt` | Static |
| Developer tooling | `docs/_dev/` | Static |
| Read the Docs config | `.readthedocs.yaml` | Static |
| Release note templates | `docs/release-notes/template/` | Static |

## Get started

### Prerequisites

- Python 3.15 (matches CI)
- Git 2.27+
- Copier installed: `pipx install copier` or `uv tool install copier`

### Onboard

From the root of your downstream repository:

```bash
copier copy gh:canonical/platform-engineering-documentation-files.git .
```

Copier will prompt you with a series of questions about your project (name, URLs,
license, etc.). Answer them to generate your documentation scaffold.

After generation, review the changes and commit.

## Contributing to this template

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the full contribution process,
including coding standards, tests, skills, and documentation checks.

To make changes to the template itself:

1. Edit files under `template/` — these are what get rendered into downstream repositories.
   - Files ending in `.jinja` are Jinja2 templates that use variables from `copier.yml`.
   - Files without `.jinja` are copied as-is.
2. If you add new variables, update `copier.yml` with the corresponding questions.
3. Test your changes.
4. Submit a pull request.

## Testing

The repository includes an integration test that validates the template generates a
working Sphinx documentation project. It runs `copier copy` with two answer scenarios
and builds the output with `make html`, which is configured to fail on any warning.
The test injects fixture pages that exercise the bundled Sphinx extensions (Mermaid
diagrams including `C4Context`, sphinx-design, sphinx-tabs, sphinx-terminal,
sphinx-config-options, sphinx-youtube-links, sphinx-roles, related links, redirects,
and an intersphinx cross-reference) and then asserts that the expected output
artifacts were generated (`llms.txt`, the sitemap, the 404 page, redirect pages, and
the rendered extension output). The tests run locally and are required to pass on all
pull requests.

* Full scenario (all fields populated): `bash tests/test_build.sh`
* Minimal scenario (only required fields): `bash tests/test_build.sh minimal`

To additionally run the external link check (optional; depends on network access and
third-party sites, so it is kept out of the default CI run):

* `RUN_LINKCHECK=1 bash tests/test_build.sh`

**Requirements**: Python 3.15 with the `venv` module, Git 2.27+, GNU Make, and Copier (`pipx install copier`).
