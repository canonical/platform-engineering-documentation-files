#!/usr/bin/env python3
"""Rewrite one marked section of a pull request body.

A scheduled sync creates at most one PR per Sphinx Stack release, but the
``conf.py`` analysis runs again every time, so posting a fresh comment adds a new
noise entry on each run. This script keeps a single section of the PR body
up to date instead.

The section is delimited by the marker comments, which makes the replacement
idempotent and leaves any human-written prose around it untouched.

Usage:
    python3 scripts/upsert_pr_summary.py --branch chore/sync-x --summary summary.md
"""

import argparse
import os
import sys
from pathlib import Path

from github_api import GitHub, GitHubError

MARKER = "conf-py-analysis"


def section_bounds(body: str, marker: str = MARKER) -> tuple[int, int] | None:
    """Return the (start, end) offsets of the marked section, if present."""
    start_tag = f"<!-- {marker}:start -->"
    end_tag = f"<!-- {marker}:end -->"
    start = body.find(start_tag)
    if start < 0:
        return None
    # Search for the closing tag after the opening one, so a stray closing tag
    # earlier in the body cannot produce a negative slice.
    end = body.find(end_tag, start + len(start_tag))
    if end < 0:
        return None
    return start, end + len(end_tag)


def upsert_section(body: str, summary: str, marker: str = MARKER) -> str:
    """Return ``body`` with the marked section replaced by ``summary``."""
    block = f"<!-- {marker}:start -->\n{summary.strip()}\n<!-- {marker}:end -->"
    bounds = section_bounds(body, marker)
    if bounds is None:
        body = body.rstrip()
        return f"{body}\n\n{block}\n" if body else f"{block}\n"
    start, end = bounds
    return f"{body[:start]}{block}{body[end:]}"


def find_pull_request(api: GitHub, repository: str, branch: str) -> int | None:
    """Return the number of the open PR whose head is ``branch``."""
    owner = repository.split("/")[0]
    pulls = api.request(
        "GET",
        f"/repos/{repository}/pulls?state=open&head={owner}:{branch}&per_page=1",
    )
    if not pulls:
        return None
    return pulls[0]["number"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--branch", required=True, help="Head branch of the PR to update")
    parser.add_argument("--summary", required=True, help="File holding the section content")
    parser.add_argument("--repository", default=None)
    parser.add_argument("--marker", default=MARKER)
    parser.add_argument("--api-url", default=None)
    args = parser.parse_args(argv)

    repository = args.repository or os.environ.get("GITHUB_REPOSITORY")
    if not repository:
        print("ERROR: --repository or GITHUB_REPOSITORY is required", file=sys.stderr)
        return 1

    summary = Path(args.summary).read_text()
    try:
        api = GitHub.from_env(args.api_url)
        number = find_pull_request(api, repository, args.branch)
        if number is None:
            print(f"No open pull request for {args.branch}; nothing to update.")
            return 0
        pull = api.request("GET", f"/repos/{repository}/pulls/{number}")
        body = upsert_section(pull.get("body") or "", summary, args.marker)
        api.request("PATCH", f"/repos/{repository}/pulls/{number}", {"body": body})
    except GitHubError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"Updated the analysis section of pull request #{number}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
