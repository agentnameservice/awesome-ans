# SPDX-License-Identifier: Apache-2.0
"""Offline unit tests for scripts/generate_catalog.py."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import generate_catalog  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

VALID_README = """# Awesome ANS

## Start Here

Documentation section, no entries parsed here.

- [not-an-entry](https://github.com/x/y) - this section is not a catalog section.

## Specifications

- [ans-spec](https://github.com/agentnameservice/ans-spec) - Specifications.
- [trust-index-spec](https://github.com/agentnameservice/trust-index-spec) - Trust spec.

## Examples and recipes

- [ans-connectors](https://github.com/agentnameservice/ans-connectors) - Recipes.
- [Java protocol examples](https://github.com/agentnameservice/ans-sdk-java/tree/main/ans-sdk-agent-client/examples) - Examples.
"""


def write_tmp(tmpdir, name, content):
    path = Path(tmpdir) / name
    path.write_text(content, encoding="utf-8")
    return path


class DeriveIdTest(unittest.TestCase):
    def test_project_id(self):
        entry_id, parent = generate_catalog.derive_id(
            "https://github.com/agentnameservice/ans-sdk-go", 1
        )
        self.assertEqual(entry_id, "github:agentnameservice/ans-sdk-go")
        self.assertIsNone(parent)

    def test_child_id_from_tree_link(self):
        entry_id, parent = generate_catalog.derive_id(
            "https://github.com/agentnameservice/ans-sdk-java/tree/main/ans-sdk-agent-client/examples",
            1,
        )
        self.assertEqual(
            entry_id,
            "github:agentnameservice/ans-sdk-java:path:ans-sdk-agent-client/examples",
        )
        self.assertEqual(parent, "github:agentnameservice/ans-sdk-java")

    def test_child_id_from_blob_link_case_preserving(self):
        entry_id, parent = generate_catalog.derive_id(
            "https://github.com/agentnameservice/ans-spec/blob/spec-v0.1/spec/discovery-profiles/ANS-DnsAid.md",
            1,
        )
        self.assertEqual(
            entry_id,
            "github:agentnameservice/ans-spec:path:spec/discovery-profiles/ANS-DnsAid.md",
        )
        self.assertEqual(parent, "github:agentnameservice/ans-spec")

    def test_non_github_url(self):
        entry_id, parent = generate_catalog.derive_id("https://ansinfo.ai/ecosystem/", 1)
        self.assertEqual(entry_id, "url:https://ansinfo.ai/ecosystem/")
        self.assertIsNone(parent)

    def test_trailing_slash_project(self):
        entry_id, parent = generate_catalog.derive_id(
            "https://github.com/agentnameservice/ans/", 1
        )
        self.assertEqual(entry_id, "github:agentnameservice/ans")
        self.assertIsNone(parent)


class ParseReadmeTest(unittest.TestCase):
    def test_valid_readme_parses_entries(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            readme = write_tmp(tmpdir, "README.md", VALID_README)
            entries = generate_catalog.parse_readme(readme)
        self.assertEqual(len(entries), 4)
        by_id = {entry["id"]: entry for entry in entries}
        self.assertIn("github:agentnameservice/ans-spec", by_id)
        child = by_id[
            "github:agentnameservice/ans-sdk-java:path:ans-sdk-agent-client/examples"
        ]
        self.assertEqual(child["parent"], "github:agentnameservice/ans-sdk-java")
        self.assertEqual(child["category"], "examples-and-recipes")
        self.assertEqual(child["evidence"], [])

    def test_non_catalog_section_entries_ignored(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            readme = write_tmp(tmpdir, "README.md", VALID_README)
            entries = generate_catalog.parse_readme(readme)
        self.assertNotIn("github:x/y", {entry["id"] for entry in entries})

    def test_unsorted_entries_rejected(self):
        bad = VALID_README.replace(
            "- [ans-spec](https://github.com/agentnameservice/ans-spec) - Specifications.\n"
            "- [trust-index-spec](https://github.com/agentnameservice/trust-index-spec) - Trust spec.",
            "- [trust-index-spec](https://github.com/agentnameservice/trust-index-spec) - Trust spec.\n"
            "- [ans-spec](https://github.com/agentnameservice/ans-spec) - Specifications.",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            readme = write_tmp(tmpdir, "README.md", bad)
            with self.assertRaises(generate_catalog.CatalogError) as ctx:
                generate_catalog.parse_readme(readme)
        self.assertIn("alphabetical", str(ctx.exception))

    def test_duplicate_ids_rejected(self):
        bad = VALID_README.replace(
            "- [trust-index-spec](https://github.com/agentnameservice/trust-index-spec) - Trust spec.",
            "- [ans-spec-again](https://github.com/agentnameservice/ans-spec) - Trust spec.",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            readme = write_tmp(tmpdir, "README.md", bad)
            with self.assertRaises(generate_catalog.CatalogError) as ctx:
                generate_catalog.parse_readme(readme)
        self.assertIn("duplicate id", str(ctx.exception))

    def test_malformed_entry_rejected(self):
        bad = VALID_README.replace(
            "- [ans-spec](https://github.com/agentnameservice/ans-spec) - Specifications.",
            "- [ans-spec](https://github.com/agentnameservice/ans-spec) - no terminal period",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            readme = write_tmp(tmpdir, "README.md", bad)
            with self.assertRaises(generate_catalog.CatalogError) as ctx:
                generate_catalog.parse_readme(readme)
        self.assertIn("must match", str(ctx.exception))

    def test_http_url_rejected(self):
        bad = VALID_README.replace(
            "- [ans-spec](https://github.com/agentnameservice/ans-spec) - Specifications.",
            "- [ans-spec](http://github.com/agentnameservice/ans-spec) - Specifications.",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            readme = write_tmp(tmpdir, "README.md", bad)
            with self.assertRaises(generate_catalog.CatalogError):
                generate_catalog.parse_readme(readme)


class FeedSyncTest(unittest.TestCase):
    def test_repo_feed_is_in_sync(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "generate_catalog.py"), "--check"],
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_feed_schema_version_and_shape(self):
        feed = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(feed["version"], "ans-catalog.v1")
        self.assertGreaterEqual(len(feed["entries"]), 10)
        for entry in feed["entries"]:
            self.assertTrue(entry["id"])
            self.assertIn("parent", entry)
            self.assertTrue(entry["url"].startswith("https://"))
            self.assertIsInstance(entry["evidence"], list)


if __name__ == "__main__":
    unittest.main()
