# Catalog feed

`catalog.json` is the machine-readable export of this list. It is generated from the README entries by `scripts/generate_catalog.py` and reviewed in the same pull request as the entries it describes, so downstream indexes can consume reviewed ANS project metadata without scraping Markdown.

The generator is offline and deterministic. It performs no network access, and continuous integration only verifies that the committed feed matches the README; it never commits or publishes on its own.

## Schema `ans-catalog.v1`

Top level:

| Field | Type | Meaning |
| --- | --- | --- |
| `version` | string | Feed schema version, currently `ans-catalog.v1`. |
| `entries` | array | One object per README catalog entry, in README order. |

Entry:

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | string | Stable identifier (see below). |
| `parent` | string or null | Stable identifier of the parent project for child entries; null for projects. |
| `name` | string | Display name from the README entry. |
| `url` | string | Canonical link from the README entry. |
| `description` | string | One-line description from the README entry. |
| `category` | string | README section slug, such as `sdks-and-cli`. |
| `evidence` | array | Dated evidence objects (see below); empty until evidence is accepted by review. |

## Stable identifiers

- A project entry linking to a GitHub repository uses `github:owner/repo`, written as linked.
- An entry linking to a tree or blob path inside a repository is a **child entry** and uses `github:owner/repo:path:<case-preserving path>`, with `parent` set to the project's identifier. A child entry is part of its parent project — examples, recipes, and documentation inside another repository are not independent projects.
- A resource outside GitHub uses `url:<canonical url>`.

Identifiers are stable labels for linking, not ownership claims. Deep links must use a single-segment ref such as `main` or a tag so the path can be separated from the ref unambiguously.

## Evidence contract

Entries may carry dated evidence linking them to reviewed, reproducible proof of integration. Evidence is added only through a reviewed pull request — never automatically, and never from an untrusted build artifact.

Each evidence object:

| Field | Type | Meaning |
| --- | --- | --- |
| `type` | string | Evidence kind, such as `connector-recipe` or `readiness-report`. |
| `url` | string | Link to the accepted artifact, recipe path, or report. |
| `date` | string | Capture or acceptance date, ISO `YYYY-MM-DD`. |
| `score` | integer | Optional 0–100 score from the reviewed `ans-cli readiness check` report. |
| `grade` | string | Optional letter grade (`A`–`F`) matching the readiness score. |
| `labels` | array | Any of `recipe_tested`, `live_identity_verified`, `client_tested` — only when the corresponding evidence actually exists. |
| `note` | string | Optional short context, such as the tested version or profile. |

Rules:

- A listing never requires evidence. Documented integrations may be listed without a connector recipe, and a missing evidence array says nothing about a project's quality.
- Labels describe what was actually tested. Local fixture evidence is `recipe_tested` at most; it is not live identity verification, and fixture-scoped tests never justify `live_identity_verified`.
- Live evidence older than 30 days is stale and should be refreshed or removed before being presented as current.
- A readiness score is not a security certification, a registration claim, or a Trust Index evaluation, and no score is required for listing.

### Preview — pending review

The following illustrates how an accepted connector recipe would link once the [ans-connectors](https://github.com/agentnameservice/ans-connectors) submission workflow completes review. It is a labeled example only, not live data:

```json
{
  "id": "github:agentnameservice/ans-gateway-auth:path:examples/mcpecho",
  "parent": "github:agentnameservice/ans-gateway-auth",
  "evidence": [
    {
      "type": "connector-recipe",
      "url": "https://github.com/agentnameservice/ans-connectors/tree/main/recipes/remote-mcp/ans-gateway-auth-mcpecho",
      "date": "2026-01-06",
      "score": 100,
      "grade": "A",
      "labels": ["recipe_tested"],
      "note": "Readiness report from the accepting pull request; fixture-scoped, not live identity verification."
    }
  ]
}
```
