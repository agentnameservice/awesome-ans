#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Post-merge ANS community blog invitation classifier and publisher for awesome-ans.

Default-off and dry-run safe: live writes happen ONLY when --send is passed AND
ANS_BLOG_INVITE_ENABLED=true. Compares catalog.json stable project IDs and
categories at base vs merge commit; never executes contributor code or trusts
unvalidated PR text.
"""

import argparse
import base64
import json
import os
import re
import sys
import urllib.request

EXPECTED_REPO = "agentnameservice/awesome-ans"
SHORT_REPO = "awesome-ans"
CONTRIBUTION_LABEL = "Awesome ANS listing"
QUALIFYING_CATEGORIES = {
    "integrations-and-gateways",
    "examples-and-recipes",
    "sdks-and-cli",
    "reference-implementations",
}
BOT_LOGIN_RE = re.compile(r"\[bot\]$", re.IGNORECASE)
REVERT_TITLE_RE = re.compile(r"^revert\b", re.IGNORECASE)
SAFE_LOGIN_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
INVITE_MARKER_PREFIX = "<!-- ans-blog-invite:"


def build_marker(pr_number: int) -> str:
    return f"<!-- ans-blog-invite:v1:{EXPECTED_REPO}#{pr_number} -->"


def render_invitation(login: str, pr_number: int) -> str:
    if not SAFE_LOGIN_RE.match(login):
        raise ValueError(f"Unsafe GitHub login: {login!r}")
    if not isinstance(pr_number, int) or pr_number <= 0:
        raise ValueError(f"Invalid PR number: {pr_number!r}")

    guide_url = f"https://ansinfo.ai/blog/submit/?repo={SHORT_REPO}&pr={pr_number}"
    pr_url = f"https://github.com/{EXPECTED_REPO}/pull/{pr_number}"
    return (
        f"{build_marker(pr_number)}\n"
        f"Thanks for contributing to ANS, @{login}! Your {CONTRIBUTION_LABEL} has been merged. "
        f"You can now submit a community blog post about it.\n\n"
        "What did you build, and what would you do differently if you were starting today? "
        "Walk readers through one example they can run.\n\n"
        f"**[Start your article]({guide_url})** · [Submission guidelines](https://ansinfo.ai/blog/submit/)\n\n"
        f"Include [this pull request]({pr_url}) as your contribution and link to the code you tested. "
        "ANS maintainers review each article before publication.\n"
    )


def has_existing_bot_invite(comments: list[dict], pr_number: int) -> bool:
    needle = f"{EXPECTED_REPO}#{pr_number}"
    for comment in comments:
        user = comment.get("user") or {}
        if user.get("login") != "github-actions[bot]" or user.get("type") != "Bot":
            continue
        body = str(comment.get("body") or "")
        if INVITE_MARKER_PREFIX in body and needle in body:
            return True
    return False


def _root_entries_by_id(catalog: dict | None) -> dict[str, dict]:
    if not isinstance(catalog, dict):
        return {}
    out: dict[str, dict] = {}
    for entry in catalog.get("resources") or []:
        eid = str(entry.get("id") or "")
        if not eid or ":path:" in eid or entry.get("parent"):
            continue
        out[eid] = entry
    return out


def _entry_owner(entry: dict) -> str:
    eid = str(entry.get("id") or "")
    if eid.startswith("github:"):
        rest = eid[len("github:") :]
        return rest.split("/", 1)[0].lower()
    return ""


def classify_pr(
    pr: dict,
    files: list[dict],
    base_catalog: dict | None,
    head_catalog: dict | None,
    *,
    default_branch: str = "main",
    confirm_ambiguous: bool = False,
) -> tuple[str, str]:
    base_repo = ((pr.get("base") or {}).get("repo") or {}).get("full_name", "")
    if base_repo.lower() != EXPECTED_REPO.lower():
        return "SKIP", f"base repo {base_repo!r} does not match {EXPECTED_REPO}"
    if (pr.get("base") or {}).get("ref") != default_branch:
        return "SKIP", f"target branch is not {default_branch}"
    if not pr.get("merged") or not pr.get("merged_at"):
        return "SKIP", "pull request was closed without merging"

    user = pr.get("user") or {}
    login = str(user.get("login") or "")
    if not login or user.get("type") == "Bot" or BOT_LOGIN_RE.search(login):
        return "SKIP", f"bot or missing author ({login!r})"
    if not SAFE_LOGIN_RE.match(login):
        return "SKIP", f"invalid author login ({login!r})"

    title = str(pr.get("title") or "")
    if REVERT_TITLE_RE.match(title):
        return "SKIP", "revert pull request"

    filenames = {str(f.get("filename") or "") for f in files}
    if "README.md" not in filenames or "catalog.json" not in filenames:
        return "SKIP", "PR did not update both README.md and catalog.json"

    before = _root_entries_by_id(base_catalog)
    after = _root_entries_by_id(head_catalog)

    new_qualifying: list[dict] = []
    for eid, entry in after.items():
        if eid in before:
            continue
        category = str(entry.get("category") or "")
        if category in QUALIFYING_CATEGORIES:
            new_qualifying.append(entry)

    if not new_qualifying:
        return "SKIP", "no new root integration/example listing added in catalog.json"

    # Check whether PR author directly owns at least one newly listed project
    if any(_entry_owner(e) == login.lower() for e in new_qualifying):
        return "INVITE", f"added qualifying listing(s): {', '.join(e['id'] for e in new_qualifying[:3])}"

    if confirm_ambiguous:
        return "INVITE", f"maintainer-confirmed team/curator listing(s): {', '.join(e['id'] for e in new_qualifying[:3])}"
    return "AMBIGUOUS", f"PR author @{login} differs from listed repo owner(s); requires maintainer confirmation via replay"


class GitHubApiClient:
    def __init__(self, token: str, timeout: int = 10):
        self.token = token
        self.timeout = timeout

    def _request(self, method: str, path: str, payload: dict | None = None):
        url = f"https://api.github.com{path}"
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "awesome-ans-blog-invite",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def get_pull(self, pr_number: int) -> dict:
        return self._request("GET", f"/repos/{EXPECTED_REPO}/pulls/{pr_number}")

    def get_pull_files(self, pr_number: int, max_pages: int = 10) -> list[dict]:
        all_files: list[dict] = []
        for page in range(1, max_pages + 1):
            batch = self._request("GET", f"/repos/{EXPECTED_REPO}/pulls/{pr_number}/files?per_page=100&page={page}")
            all_files.extend(batch)
            if len(batch) < 100:
                return all_files
        raise RuntimeError("PR file list exceeded 1000 files")

    def get_catalog_at_ref(self, ref: str) -> dict | None:
        if not ref:
            return None
        resp = self._request("GET", f"/repos/{EXPECTED_REPO}/contents/catalog.json?ref={ref}")
        raw = base64.b64decode(resp["content"]).decode("utf-8")
        return json.loads(raw)

    def get_issue_comments(self, pr_number: int, max_pages: int = 10) -> list[dict]:
        all_comments: list[dict] = []
        for page in range(1, max_pages + 1):
            batch = self._request("GET", f"/repos/{EXPECTED_REPO}/issues/{pr_number}/comments?per_page=100&page={page}")
            all_comments.extend(batch)
            if len(batch) < 100:
                return all_comments
        raise RuntimeError("PR comment list exceeded 1000 comments")

    def create_issue_comment(self, pr_number: int, body: str) -> dict:
        return self._request("POST", f"/repos/{EXPECTED_REPO}/issues/{pr_number}/comments", {"body": body})


def process_pr(
    client,
    pr_number: int,
    *,
    send: bool = False,
    enabled: bool = False,
    confirm_ambiguous: bool = False,
    default_branch: str = "main",
) -> dict:
    pr = client.get_pull(pr_number)
    files = client.get_pull_files(pr_number)
    base_sha = (pr.get("base") or {}).get("sha", "")
    merge_sha = pr.get("merge_commit_sha") or ""
    base_catalog = client.get_catalog_at_ref(base_sha) if base_sha else None
    head_catalog = client.get_catalog_at_ref(merge_sha) if merge_sha else None

    decision, reason = classify_pr(
        pr,
        files,
        base_catalog,
        head_catalog,
        default_branch=default_branch,
        confirm_ambiguous=confirm_ambiguous,
    )
    if decision != "INVITE":
        return {"status": decision.lower(), "reason": reason, "comment": None}

    comments = client.get_issue_comments(pr_number)
    if has_existing_bot_invite(comments, pr_number):
        return {"status": "skipped", "reason": "bot invitation already posted", "comment": None}

    login = pr["user"]["login"]
    body = render_invitation(login, pr_number)

    if not enabled or not send:
        return {
            "status": "dry-run",
            "reason": f"eligible ({reason}); live posting disabled or dry-run active",
            "comment": body,
        }

    client.create_issue_comment(pr_number, body)
    return {"status": "sent", "reason": reason, "comment": body}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pr", type=int, required=True, help="Merged pull request number")
    parser.add_argument("--send", action="store_true", help="Post comment if ANS_BLOG_INVITE_ENABLED=true")
    parser.add_argument("--confirm-ambiguous", action="store_true", help="Maintainer confirmation for team/curator listings")
    args = parser.parse_args()

    enabled = os.environ.get("ANS_BLOG_INVITE_ENABLED", "false").lower() == "true"
    token = os.environ.get("GITHUB_TOKEN", "")
    client = GitHubApiClient(token)

    try:
        result = process_pr(
            client,
            args.pr,
            send=args.send,
            enabled=enabled,
            confirm_ambiguous=args.confirm_ambiguous,
        )
    except Exception as exc:
        print(f"invite-blog-post failed safely: {exc}", file=sys.stderr)
        return 0

    print(f"status={result['status']} reason={result['reason']}")
    if result["comment"] and result["status"] == "dry-run":
        print("--- DRY-RUN COMMENT PREVIEW ---")
        print(result["comment"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
