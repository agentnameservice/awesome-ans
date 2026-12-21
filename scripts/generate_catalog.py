#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate and validate the awesome-ans machine-readable catalog feed.

Parses the catalog entries in README.md and writes catalog.json with stable
project and child identifiers. The generator is offline and deterministic:
it performs no network access and emits byte-identical output for identical
input.

Usage:
    python3 scripts/generate_catalog.py            # write catalog.json
    python3 scripts/generate_catalog.py --check    # verify catalog.json is in sync
    python3 scripts/generate_catalog.py --output <path>
"""

import argparse
import json
import re
import sys
from pathlib import Path

FEED_VERSION = "ans-catalog.v1"

# Ordered mapping of README section titles to feed category slugs. Only these
# sections are treated as catalog entries; every other README section is
# documentation.
CATALOG_SECTIONS = {
    "Specifications": "specifications",
    "Reference implementations": "reference-implementations",
    "SDKs and CLI": "sdks-and-cli",
    "Integrations and gateways": "integrations-and-gateways",
    "Examples and recipes": "examples-and-recipes",
    "Project and community": "project-and-community",
}

ENTRY_RE = re.compile(r"^- \[([^\]]+)\]\((https://[^)\s]+)\) - (\S.*\.)$")
SECTION_RE = re.compile(r"^## (.+)$")
GITHUB_RE = re.compile(
    r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)"
    r"(?:/(?:tree|blob)/([^/]+)/(.+))?/?$"
)


class CatalogError(Exception):
    pass


def derive_id(url, line_no):
    """Derive the stable entry identifier and optional parent from a URL.

    Project entries:   github:owner/repo
    Child entries:     github:owner/repo:path:<case-preserving path>
                       (tree/blob links into another repository; the ref must
                       be a single path segment such as main or v0.1)
    Other resources:   url:<canonical url>
    """
    match = GITHUB_RE.match(url)
    if not match:
        return f"url:{url}", None
    owner, repo, ref, path = match.groups()
    project = f"github:{owner}/{repo}"
    if ref is None:
        return project, None
    if not path:
        raise CatalogError(f"line {line_no}: deep link has no path after the ref")
    return f"{project}:path:{path}", project


def parse_readme(readme_path):
    """Parse README.md into a list of catalog entries, validating structure."""
    errors = []
    entries = []
    seen_ids = {}
    section = None
    section_entries = []

    def flush_section():
        if section is None:
            return
        names = [name for name, _ in section_entries]
        sorted_names = sorted(names, key=str.casefold)
        if names != sorted_names:
            errors.append(
                f"section '{section}': entries are not alphabetical "
                f"(expected order: {', '.join(sorted_names)})"
            )

    lines = readme_path.read_text(encoding="utf-8").splitlines()
    for line_no, line in enumerate(lines, start=1):
        heading = SECTION_RE.match(line)
        if heading:
            flush_section()
            title = heading.group(1).strip()
            section = title if title in CATALOG_SECTIONS else None
            section_entries = []
            continue
        if section is None or not line.startswith("- "):
            continue
        match = ENTRY_RE.match(line)
        if not match:
            errors.append(
                f"line {line_no}: every list item in a catalog section must match "
                "'- [Name](https://url) - Description ending with a period.'"
            )
            continue
        name, url, description = match.groups()
        entry_id, parent = derive_id(url, line_no)
        if entry_id in seen_ids:
            errors.append(
                f"line {line_no}: duplicate id '{entry_id}' "
                f"(first defined on line {seen_ids[entry_id]})"
            )
            continue
        seen_ids[entry_id] = line_no
        section_entries.append((name, line_no))
        entries.append(
            {
                "id": entry_id,
                "parent": parent,
                "name": name,
                "url": url,
                "description": description,
                "category": CATALOG_SECTIONS[section],
                "evidence": [],
            }
        )
    flush_section()

    if not entries:
        errors.append("no catalog entries found; check section headings")
    if errors:
        raise CatalogError("\n".join(errors))
    return entries


def build_feed(entries):
    return {"version": FEED_VERSION, "entries": entries}


def render(feed):
    return json.dumps(feed, indent=2, ensure_ascii=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="verify catalog.json is in sync without writing")
    parser.add_argument("--output", default=None,
                        help="write the feed to this path instead of catalog.json")
    parser.add_argument("--readme", default="README.md")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    readme_path = Path(args.readme)
    if not readme_path.is_absolute():
        readme_path = root / readme_path

    try:
        entries = parse_readme(readme_path)
    except CatalogError as exc:
        print(f"catalog validation failed:\n{exc}", file=sys.stderr)
        return 1

    rendered = render(build_feed(entries))
    output_path = Path(args.output) if args.output else root / "catalog.json"

    if args.check:
        if not output_path.exists():
            print(f"catalog check failed: {output_path} does not exist; "
                  "run scripts/generate_catalog.py", file=sys.stderr)
            return 1
        existing = output_path.read_text(encoding="utf-8")
        if existing != rendered:
            print(f"catalog check failed: {output_path} is out of sync with "
                  "README.md; run scripts/generate_catalog.py and commit the result",
                  file=sys.stderr)
            return 1
        print(f"catalog OK: {len(entries)} entries, feed in sync")
        return 0

    output_path.write_text(rendered, encoding="utf-8")
    print(f"wrote {output_path}: {len(entries)} entries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
