# SPDX-License-Identifier: Apache-2.0
"""Mocked unit tests for scripts/invite-blog-post.py in awesome-ans."""

import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent / "invite-blog-post.py"
SPEC = importlib.util.spec_from_file_location("invite_blog_post_awesome", MODULE_PATH)
mod = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(mod)


class MockClient:
    def __init__(self, pr, files, base_cat, head_cat, comments=None):
        self.pr = pr
        self.files = files
        self.base_cat = base_cat
        self.head_cat = head_cat
        self.comments = comments or []
        self.posted = []

    def get_pull(self, _n):
        return self.pr

    def get_pull_files(self, _n):
        return self.files

    def get_catalog_at_ref(self, ref):
        return self.base_cat if ref == "base_sha" else self.head_cat

    def get_issue_comments(self, _n):
        return self.comments

    def create_issue_comment(self, n, body):
        self.posted.append((n, body))
        return {"id": 999}


def make_pr(**overrides):
    base = {
        "number": 18,
        "merged": True,
        "merged_at": "2027-01-10T12:00:00Z",
        "merge_commit_sha": "merge_sha",
        "title": "feat(catalog): add alice-mcp-gateway",
        "user": {"login": "alice-dev", "type": "User"},
        "base": {
            "ref": "main",
            "sha": "base_sha",
            "repo": {"full_name": "agentnameservice/awesome-ans"},
        },
    }
    base.update(overrides)
    return base


class AwesomeAnsInviteTest(unittest.TestCase):
    def test_owner_added_integration_sends_exact_prd_copy(self):
        base_cat = {"resources": []}
        head_cat = {
            "resources": [
                {
                    "id": "github:alice-dev/mcp-gateway",
                    "category": "integrations-and-gateways",
                }
            ]
        }
        client = MockClient(
            make_pr(),
            [{"filename": "README.md"}, {"filename": "catalog.json"}],
            base_cat,
            head_cat,
        )
        res = mod.process_pr(client, 18, send=True, enabled=True)
        self.assertEqual(res["status"], "sent")
        self.assertEqual(len(client.posted), 1)
        body = client.posted[0][1]
        self.assertIn("<!-- ans-blog-invite:v1:agentnameservice/awesome-ans#18 -->", body)
        self.assertIn("Thanks for contributing to ANS, @alice-dev! Your Awesome ANS listing has been merged.", body)
        self.assertIn("https://ansinfo.ai/blog/submit/?repo=awesome-ans&pr=18", body)

    def test_curator_listing_different_owner_requires_confirmation(self):
        base_cat = {"resources": []}
        head_cat = {
            "resources": [
                {
                    "id": "github:acme-org/mcp-gateway",
                    "category": "integrations-and-gateways",
                }
            ]
        }
        client = MockClient(
            make_pr(),
            [{"filename": "README.md"}, {"filename": "catalog.json"}],
            base_cat,
            head_cat,
        )
        res = mod.process_pr(client, 18, send=True, enabled=True)
        self.assertEqual(res["status"], "ambiguous")
        self.assertEqual(len(client.posted), 0)

        res2 = mod.process_pr(client, 18, send=True, enabled=True, confirm_ambiguous=True)
        self.assertEqual(res2["status"], "sent")

    def test_skips_child_only_feed_churn_and_docs_category(self):
        base_cat = {"resources": [{"id": "github:alice-dev/mcp", "category": "integrations-and-gateways"}]}
        for head_cat, files in [
            # Child link only
            (
                {
                    "resources": [
                        {"id": "github:alice-dev/mcp", "category": "integrations-and-gateways"},
                        {"id": "github:alice-dev/mcp:path:examples/a", "parent": "github:alice-dev/mcp", "category": "examples-and-recipes"},
                    ]
                },
                [{"filename": "README.md"}, {"filename": "catalog.json"}],
            ),
            # Feed-only churn (README untouched)
            (
                {"resources": [{"id": "github:alice-dev/new", "category": "integrations-and-gateways"}]},
                [{"filename": "catalog.json"}],
            ),
            # Non-implementation category (project-and-community)
            (
                {"resources": [{"id": "github:alice-dev/notes", "category": "project-and-community"}]},
                [{"filename": "README.md"}, {"filename": "catalog.json"}],
            ),
        ]:
            client = MockClient(make_pr(), files, base_cat, head_cat)
            res = mod.process_pr(client, 18, send=True, enabled=True)
            self.assertEqual(res["status"], "skip")
            self.assertEqual(len(client.posted), 0)


if __name__ == "__main__":
    unittest.main()
