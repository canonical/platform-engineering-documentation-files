#!/usr/bin/env python3
"""Publish suggested file changes as a GitHub-verified commit.

This repository enforces a ``required_signatures`` ruleset on every branch, so a
``git commit`` created on a GitHub-hosted runner cannot be pushed: the runner holds
no signing key and the commit is unsigned, which is rejected with
``GH013: Commits must have verified signatures``.

Commits created through the Git Data REST API are different. GitHub authors the
object itself and signs it, which is why ``canonical/create-pull-request`` can push
to this repository while ``git push`` cannot. This script takes the same path. It
uploads the changed blobs, builds a tree on top of the branch's current tree,
creates the commit, and advances the branch ref without ever pushing.

The script is intentionally narrow:

* It only commits paths inside ``DEFAULT_ALLOWED_PATHS``. Anything else is a
  violation and aborts the whole commit, so a runaway agent cannot touch the test
  harness, the workflow definitions, or the published documentation.
* It fast-forwards the ref, never force-updates it, and re-reads the ref
  immediately before writing so a concurrent push is reported rather than lost.
* It never runs a shell command that writes to the repository. The working tree is
  only read.

Usage:
    python3 scripts/commit_agent_changes.py --branch chore/sync-x --message "..." --check
    python3 scripts/commit_agent_changes.py --branch chore/sync-x --message "..." --dry-run
    python3 scripts/commit_agent_changes.py --branch chore/sync-x --message "..."
"""

import argparse
import base64
import os
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

from github_api import GitHub, GitHubError

DEFAULT_AUTHOR_NAME = "github-actions[bot]"
DEFAULT_AUTHOR_EMAIL = "41898282+github-actions[bot]@users.noreply.github.com"

# Only these paths may be committed by this script. Directories end with "/".
# This is the set of files the update-conf-py skill is allowed to write, and it is
# deliberately narrower than "everything the agent touched": the test harness,
# the workflows, and the published documentation are all outside it. docs/ is
# included because the requirements ripple check writes
# template/docs/requirements.txt, which lives under template/.
DEFAULT_ALLOWED_PATHS = (
    "template/",
    "copier.yml",
    "scripts/conf_divergences.json",
    "scripts/conf_section_map.json",
    "scripts/extract_conf_values.py",
    "skills/onboard-existing-docs/",
)

# Branches this script must never advance, regardless of the allowlist.
PROTECTED_BRANCHES = frozenset({"main", "master"})

FILE_MODE = "100644"
EXEC_MODE = "100755"
SYMLINK_MODE = "120000"


class Change(NamedTuple):
    """One pending change in the working tree."""

    path: str
    status: str  # "added", "modified", or "deleted"
    mode: str
    content: bytes | None  # None for deletions


class PublishError(GitHubError):
    """Raised when the commit cannot be created safely."""


def git(repo: Path, *args: str) -> str:
    """Run a read-only git command and return its stdout."""
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise PublishError(f"git {' '.join(args)} failed: {result.stderr.decode().strip()}")
    return result.stdout.decode()


def _mode_for(repo: Path, path: str, base_ref: str) -> str:
    """Return the tree mode for a path, preferring what git already tracks."""
    tracked = git(repo, "ls-tree", base_ref, "--", path).strip()
    if tracked:
        return tracked.split()[0]
    if (repo / path).is_symlink():
        return SYMLINK_MODE
    return EXEC_MODE if os.access(repo / path, os.X_OK) else FILE_MODE


def working_tree_changes(repo: Path, base_ref: str = "HEAD") -> list[Change]:
    """Read the working tree and describe every pending change.

    ``--no-renames`` keeps the porcelain output to one record per path, so a
    rename shows up as one addition and one deletion.
    """
    raw = git(
        repo,
        "status",
        "--porcelain=v1",
        "-z",
        "--no-renames",
        "--untracked-files=all",
    )
    changes: list[Change] = []
    for record in raw.split("\0"):
        if not record:
            continue
        code, path = record[:2], record[3:]
        if code == "??":
            status = "added"
        elif "D" in code:
            status = "deleted"
        elif "A" in code:
            status = "added"
        else:
            status = "modified"
        changes.append(_describe(repo, path, status, base_ref))
    return sorted(changes, key=lambda change: change.path)


def _describe(repo: Path, path: str, status: str, base_ref: str) -> Change:
    mode = _mode_for(repo, path, base_ref)
    if status == "deleted":
        return Change(path, status, mode, None)
    target = repo / path
    if target.is_symlink():
        return Change(path, status, SYMLINK_MODE, os.readlink(target).encode())
    return Change(path, status, mode, target.read_bytes())


def path_allowed(path: str, allowed: tuple[str, ...] | list[str]) -> bool:
    """Return True when the path is inside an allowed file or directory."""
    for entry in allowed:
        if entry.endswith("/"):
            if path.startswith(entry):
                return True
        elif path == entry:
            return True
    return False


def find_violations(
    changes: list[Change], allowed: tuple[str, ...] | list[str] = DEFAULT_ALLOWED_PATHS
) -> list[str]:
    """Return the changed paths that fall outside the allowlist."""
    return [change.path for change in changes if not path_allowed(change.path, allowed)]


def publish(
    api: GitHub,
    repository: str,
    branch: str,
    changes: list[Change],
    message: str,
    expected_base: str | None = None,
    author_name: str = DEFAULT_AUTHOR_NAME,
    author_email: str = DEFAULT_AUTHOR_EMAIL,
) -> str:
    """Create a verified commit on ``branch`` and fast-forward the ref to it.

    ``expected_base`` is the commit the caller built its changes against. When the
    branch has moved since, the commit is abandoned rather than written on top of
    content nobody reviewed.
    """
    ref = api.request("GET", f"/repos/{repository}/git/ref/heads/{branch}")["object"]["sha"]
    if expected_base is not None and ref != expected_base:
        raise PublishError(
            f"branch {branch} moved from {expected_base} to {ref}; "
            "nothing committed, re-run the analysis against the new head"
        )

    base_tree = api.request("GET", f"/repos/{repository}/git/commits/{ref}")["tree"]["sha"]

    entries = []
    for change in changes:
        sha = None
        if change.content is not None:
            blob = api.request(
                "POST",
                f"/repos/{repository}/git/blobs",
                {
                    "content": base64.b64encode(change.content).decode(),
                    "encoding": "base64",
                },
            )
            sha = blob["sha"]
        entries.append({"path": change.path, "mode": change.mode, "type": "blob", "sha": sha})

    tree = api.request(
        "POST",
        f"/repos/{repository}/git/trees",
        {"base_tree": base_tree, "tree": entries},
    )["sha"]

    # Leaving out "committer" is deliberate: GitHub then signs the commit as
    # "GitHub <noreply@github.com>" and the required_signatures rule is satisfied.
    commit = api.request(
        "POST",
        f"/repos/{repository}/git/commits",
        {
            "message": message,
            "tree": tree,
            "parents": [ref],
            "author": {"name": author_name, "email": author_email},
        },
    )["sha"]

    # force=false makes GitHub reject the update if the ref moved, instead of
    # silently discarding whatever landed there.
    api.request(
        "PATCH",
        f"/repos/{repository}/git/refs/heads/{branch}",
        {"sha": commit, "force": False},
    )
    return commit


def render_summary(changes: list[Change]) -> str:
    """Describe the pending changes for the workflow log."""
    lines = [f"  {change.status:9} {change.mode}  {change.path}" for change in changes]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-dir", default=".", help="Repository checkout to read")
    parser.add_argument("--branch", help="Branch to advance")
    parser.add_argument("--message", help="Commit message")
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY"))
    parser.add_argument(
        "--api-url", default=os.environ.get("GITHUB_API_URL", "https://api.github.com")
    )
    parser.add_argument("--expected-base", default=None)
    parser.add_argument("--author-name", default=DEFAULT_AUTHOR_NAME)
    parser.add_argument("--author-email", default=DEFAULT_AUTHOR_EMAIL)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Only validate the allowlist; touch no network and commit nothing",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report the tree that would be created without writing anything",
    )
    args = parser.parse_args(argv)

    repo = Path(args.repo_dir).resolve()

    if not args.check:
        missing = [
            flag
            for flag, value in (("--branch", args.branch), ("--message", args.message))
            if not value
        ]
        if missing:
            parser.error(f"the following arguments are required: {', '.join(missing)}")
        if args.branch in PROTECTED_BRANCHES:
            print(
                f"ERROR: refusing to commit to protected branch {args.branch}",
                file=sys.stderr,
            )
            return 1

    changes = working_tree_changes(repo)
    if not changes:
        print("No changes to commit.")
        return 0

    print(f"Pending changes{'' if args.branch is None else f' for {args.branch}'}:")
    print(render_summary(changes), flush=True)

    violations = find_violations(changes)
    if violations:
        print("", file=sys.stderr)
        print("ERROR: the changes below are outside the allowed paths:", file=sys.stderr)
        for path in violations:
            print(f"  - {path}", file=sys.stderr)
        print("", file=sys.stderr)
        print(
            "Nothing was committed, so the sync pull request is unchanged. The "
            "analysis report is still attached to this workflow run.",
            file=sys.stderr,
        )
        return 1

    if args.check:
        print("All changes fall inside the allowed paths.")
        return 0

    if args.dry_run:
        print(f"Would create a commit on {args.branch}; no network calls made.")
        return 0

    if not args.repository:
        print("ERROR: --repository or GITHUB_REPOSITORY is required", file=sys.stderr)
        return 1

    try:
        commit = publish(
            GitHub.from_env(args.api_url),
            args.repository,
            args.branch,
            changes,
            args.message,
            expected_base=args.expected_base,
            author_name=args.author_name,
            author_email=args.author_email,
        )
    except GitHubError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        print("Nothing was committed.", file=sys.stderr)
        return 1
    print(f"Created verified commit {commit} on {args.branch}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
