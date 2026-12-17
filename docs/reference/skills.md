# Skills

This repository includes a `skills/` directory containing AI skills to assist in common tasks related to this solution.

## Onboarding a repository with preexisting files

The `onboard-existing-docs` skill onboards a downstream repository that already has documentation
tooling files contained in this solution.

The skill uses a multi-phase approach to audit the existing files, runs Copier to generate the
solution's scaffold, and re-applies the repository's customizations.

### Assumptions

- The downstream repository has Python 3.10+, Git 2.27+, and Copier installed.
- Documentation already lives under `docs/` in the downstream repository.
- The downstream repository contains unmanaged copies of one or more files that
  overlap with the template's generated output.

See also: [`skills/onboard-existing-docs/SKILL.md`](../../skills/onboard-existing-docs/SKILL.md)

## Syncing updates for `conf.py`

The `update-conf-py` skill applies upstream `canonical/sphinx-stack` `conf.py` changes to
this solution's templated `template/docs/conf.py.jinja`.

The skill consumes a deterministic JSON report produced by `scripts/analyze_conf_diff.py`,
applies high-confidence changes mechanically, and makes judgment calls for flagged changes
while respecting intentional divergences. It is invoked from the `analyze-conf-py` job in the
`sphinx-stack-sync` workflow.

The job runs the agent unattended with `read` and `write` permissions only, so the agent
never executes a shell command and never runs the template build. Its edits are published as
a commit created through the GitHub API, which GitHub signs (see
[the update lifecycle](update-lifecycle.md)). The `test` workflow then validates the pull
request: `lint`, `unit`, and `tests/test_build.sh` in both the `minimal` and `full` scenarios.
Because the agent is best-effort, a run that produces nothing still leaves the sync PR intact
and `analysis.json` attached to the workflow run for a human to apply by hand.

### Assumptions

- The `analyze_conf_diff.py` script has already produced an `analysis.json` report comparing
  two upstream `sphinx-stack` versions.
- The divergence manifest (`scripts/conf_divergences.json`) and section map
  (`scripts/conf_section_map.json`) are available and up to date.
- CI runs the template build; the skill does not need shell access to self-validate.

See also: [`.github/skills/update-conf-py/SKILL.md`](../../.github/skills/update-conf-py/SKILL.md)
