"""Unit tests for scripts/commit_agent_changes.py and scripts/upsert_pr_summary.py.

Run with: python3 -m unittest discover -s tests -v
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import commit_agent_changes as cac  # noqa: E402
import upsert_pr_summary as ups  # noqa: E402


def git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        env={
            **os.environ,
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
        },
    )


class RepositoryCase(unittest.TestCase):
    """Create a throwaway git repository for the working-tree tests."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        git(self.root, "init", "--quiet", "--initial-branch=main")
        (self.root / "template").mkdir()
        (self.root / "template" / "conf.py.jinja").write_text("old\n")
        (self.root / "README.md").write_text("readme\n")
        script = self.root / "tests" / "test_build.sh"
        script.parent.mkdir()
        script.write_text("#!/bin/sh\nexit 0\n")
        script.chmod(0o755)
        git(self.root, "add", "-A")
        git(self.root, "commit", "--quiet", "-m", "initial")

    def tearDown(self) -> None:
        self._tmp.cleanup()


class WorkingTreeChangesTest(RepositoryCase):
    def test_reports_modified_added_and_deleted_paths(self) -> None:
        (self.root / "template" / "conf.py.jinja").write_text("new\n")
        (self.root / "template" / "conf.py").write_text("generated\n")
        (self.root / "README.md").unlink()

        changes = {change.path: change for change in cac.working_tree_changes(self.root)}

        self.assertEqual(changes["template/conf.py.jinja"].status, "modified")
        self.assertEqual(changes["template/conf.py.jinja"].content, b"new\n")
        self.assertEqual(changes["template/conf.py"].status, "added")
        self.assertEqual(changes["README.md"].status, "deleted")
        self.assertIsNone(changes["README.md"].content)

    def test_preserves_executable_mode_from_the_index(self) -> None:
        (self.root / "tests" / "test_build.sh").write_text("#!/bin/sh\nexit 1\n")

        changes = {c.path: c for c in cac.working_tree_changes(self.root)}

        self.assertEqual(changes["tests/test_build.sh"].mode, cac.EXEC_MODE)

    def test_untracked_executable_is_recorded_as_executable(self) -> None:
        helper = self.root / "template" / "run.sh"
        helper.write_text("#!/bin/sh\n")
        helper.chmod(0o755)

        changes = {c.path: c for c in cac.working_tree_changes(self.root)}

        self.assertEqual(changes["template/run.sh"].status, "added")
        self.assertEqual(changes["template/run.sh"].mode, cac.EXEC_MODE)

    def test_clean_tree_reports_nothing(self) -> None:
        self.assertEqual(cac.working_tree_changes(self.root), [])


class AllowlistTest(unittest.TestCase):
    def test_directory_and_file_entries_are_allowed(self) -> None:
        allowed = ["template/", "copier.yml"]
        self.assertTrue(cac.path_allowed("template/docs/conf.py.jinja", allowed))
        self.assertTrue(cac.path_allowed("copier.yml", allowed))
        self.assertFalse(cac.path_allowed("copier.yml.bak", allowed))
        self.assertFalse(cac.path_allowed("tests/test_build.sh", allowed))

    def test_violations_name_harness_and_workflow_files(self) -> None:
        changes = [
            cac.Change("template/docs/conf.py.jinja", "modified", cac.FILE_MODE, b"x"),
            cac.Change("tests/test_build.sh", "modified", cac.EXEC_MODE, b"x"),
            cac.Change(".github/workflows/test.yml", "modified", cac.FILE_MODE, b"x"),
        ]

        self.assertEqual(
            cac.find_violations(changes),
            ["tests/test_build.sh", ".github/workflows/test.yml"],
        )

    def test_default_allowlist_excludes_the_test_harness(self) -> None:
        self.assertFalse(cac.path_allowed("tests/test_build.sh", cac.DEFAULT_ALLOWED_PATHS))
        self.assertFalse(cac.path_allowed("tox.ini", cac.DEFAULT_ALLOWED_PATHS))
        self.assertTrue(cac.path_allowed("template/docs/conf.py.jinja", cac.DEFAULT_ALLOWED_PATHS))
        self.assertTrue(
            cac.path_allowed("scripts/conf_divergences.json", cac.DEFAULT_ALLOWED_PATHS)
        )


class FakeGitHub:
    """Record requests so the publish sequence can be asserted without network."""

    def __init__(self, head: str = "base-sha", tree: str = "base-tree"):
        self.head = head
        self.base_tree = tree
        self.calls: list[tuple[str, str, dict | None]] = []

    def request(self, method: str, route: str, payload: dict | None = None) -> dict:
        self.calls.append((method, route, payload))
        if method == "GET" and route.endswith("/git/ref/heads/chore/sync"):
            return {"object": {"sha": self.head}}
        if method == "GET" and "/git/commits/" in route:
            return {"tree": {"sha": self.base_tree}}
        if route.endswith("/git/blobs"):
            return {"sha": "blob-sha"}
        if route.endswith("/git/trees"):
            return {"sha": "new-tree"}
        if route.endswith("/git/commits"):
            return {"sha": "new-commit"}
        return {}

    def route(self, suffix: str) -> tuple[str, dict | None]:
        for method, route, payload in self.calls:
            if route.endswith(suffix):
                return method, payload
        raise AssertionError(f"no request to {suffix}")


class PublishTest(unittest.TestCase):
    def setUp(self) -> None:
        self.changes = [
            cac.Change("template/docs/conf.py.jinja", "modified", cac.FILE_MODE, b"new\n"),
            cac.Change("template/docs/old.rst", "deleted", cac.FILE_MODE, None),
        ]

    def test_commit_omits_committer_so_github_signs_it(self) -> None:
        api = FakeGitHub()
        commit = cac.publish(api, "o/r", "chore/sync", self.changes, "msg")

        self.assertEqual(commit, "new-commit")
        _, payload = api.route("/git/commits")
        self.assertNotIn("committer", payload)
        self.assertEqual(payload["parents"], ["base-sha"])
        self.assertEqual(payload["tree"], "new-tree")

    def test_tree_reuses_base_tree_and_marks_deletions_with_null_sha(self) -> None:
        api = FakeGitHub()
        cac.publish(api, "o/r", "chore/sync", self.changes, "msg")

        _, payload = api.route("/git/trees")
        self.assertEqual(payload["base_tree"], "base-tree")
        entries = {entry["path"]: entry for entry in payload["tree"]}
        self.assertEqual(entries["template/docs/conf.py.jinja"]["sha"], "blob-sha")
        self.assertIsNone(entries["template/docs/old.rst"]["sha"])

    def test_blob_is_uploaded_as_base64(self) -> None:
        api = FakeGitHub()
        cac.publish(api, "o/r", "chore/sync", self.changes, "msg")

        _, payload = api.route("/git/blobs")
        self.assertEqual(payload["encoding"], "base64")
        self.assertEqual(payload["content"], "bmV3Cg==")

    def test_ref_update_is_not_forced(self) -> None:
        api = FakeGitHub()
        cac.publish(api, "o/r", "chore/sync", self.changes, "msg")

        method, payload = api.route("/git/refs/heads/chore/sync")
        self.assertEqual(method, "PATCH")
        self.assertIs(payload["force"], False)

    def test_moved_branch_aborts_before_writing_anything(self) -> None:
        api = FakeGitHub(head="moved-sha")

        with self.assertRaises(cac.PublishError) as caught:
            cac.publish(api, "o/r", "chore/sync", self.changes, "msg", expected_base="base-sha")

        self.assertIn("moved", str(caught.exception))
        written = [route for method, route, _ in api.calls if method != "GET"]
        self.assertEqual(written, [])


class UpsertSectionTest(unittest.TestCase):
    def test_appends_when_the_marker_is_absent(self) -> None:
        result = ups.upsert_section("Existing body.\n", "New summary.")
        self.assertTrue(result.startswith("Existing body.\n\n<!-- conf-py-analysis:start -->"))
        self.assertIn("New summary.", result)
        self.assertTrue(result.rstrip().endswith("<!-- conf-py-analysis:end -->"))

    def test_replaces_an_existing_section_in_place(self) -> None:
        body = ups.upsert_section("Intro.\n", "First run.")

        result = ups.upsert_section(body, "Second run.")

        self.assertIn("Second run.", result)
        self.assertNotIn("First run.", result)
        self.assertTrue(result.startswith("Intro.\n\n<!-- conf-py-analysis:start -->"))

    def test_is_idempotent(self) -> None:
        once = ups.upsert_section("Intro.\n", "Summary.")
        twice = ups.upsert_section(once, "Summary.")
        self.assertEqual(once, twice)

    def test_preserves_surrounding_content(self) -> None:
        once = ups.upsert_section("Intro.\n", "Summary.")
        result = ups.upsert_section(once + "\nFooter.\n", "Summary.")

        self.assertIn("Intro.", result)
        self.assertIn("Footer.", result)

    def test_handles_a_body_containing_only_the_section(self) -> None:
        result = ups.upsert_section(ups.upsert_section("", "Summary."), "Replaced.")

        self.assertIn("Replaced.", result)
        self.assertNotIn("Summary.", result)


if __name__ == "__main__":
    unittest.main()
