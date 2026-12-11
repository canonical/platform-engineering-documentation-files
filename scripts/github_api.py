"""Thin GitHub REST client shared by the release-automation scripts.

Only the standard library is used so the workflows do not need extra packages.
"""

import json
import os
import urllib.error
import urllib.request

DEFAULT_API_URL = "https://api.github.com"
API_VERSION = "2022-11-28"


class GitHubError(RuntimeError):
    """Raised when a GitHub API call fails."""


class GitHub:
    """Call the GitHub REST API with a token from the environment."""

    def __init__(self, token: str, api_url: str = DEFAULT_API_URL):
        if not token:
            raise GitHubError("a GitHub token is required")
        self.token = token
        self.api_url = api_url.rstrip("/")

    @classmethod
    def from_env(cls, api_url: str | None = None) -> "GitHub":
        """Build a client from GITHUB_TOKEN, falling back to GH_TOKEN."""
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not token:
            raise GitHubError("GITHUB_TOKEN or GH_TOKEN must be set")
        url = api_url or os.environ.get("GITHUB_API_URL", DEFAULT_API_URL)
        return cls(token, url)

    def request(self, method: str, route: str, payload: dict | None = None):
        """Send one request and return the decoded response body."""
        data = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(
            f"{self.api_url}{route}",
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": API_VERSION,
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read().decode()
        except urllib.error.HTTPError as error:
            detail = error.read().decode()
            raise GitHubError(f"{method} {route} failed ({error.code}): {detail}") from error
        except urllib.error.URLError as error:
            raise GitHubError(f"{method} {route} failed: {error.reason}") from error
        return json.loads(body) if body else {}
