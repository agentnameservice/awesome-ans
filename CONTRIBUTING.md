# Contributing

Sign off each commit with `git commit -s`. Follow the [ANS contribution guide](https://github.com/agentnameservice/.github/blob/main/CONTRIBUTING.md) for pull request titles, issue references, and disclosure of AI assistance.

The [project contribution policy](https://github.com/agentnameservice/governance/blob/main/CONTRIBUTING.md) sets out the review process. The [Code of Conduct](CODE_OF_CONDUCT.md) applies to all participants. Report vulnerabilities through the [security policy](SECURITY.md).

## Adding a listing

- Add exactly one line per resource to the appropriate README section, ordered alphabetically by name (case-insensitive):

  ```markdown
  - [Name](https://github.com/owner/repo) - One-line description of how it uses ANS.
  ```

  The description is a single line, ends with a period, and states what the project does rather than using marketing claims. Use HTTPS links only.
- An entry linking to a tree or blob path inside another repository becomes a child entry of that repository in the catalog feed, not an independent project. Deep links must use a single-segment ref such as `main` or a tag.
- Regenerate the feed and commit the result in the same pull request:

  ```bash
  python3 scripts/generate_catalog.py
  ```

- Validate before pushing (offline, standard library only):

  ```bash
  python3 scripts/generate_catalog.py --check
  python3 -m unittest discover -s tests -p "test_*.py"
  ```

## What qualifies

A listing is for software, examples, or documentation that integrate or implement ANS — an integration enforces verification in the request path rather than only adding a tool to an agent's tool list. Existing documented integrations may be listed without a connector recipe, and no readiness score or Trust Index evaluation is required for listing. Maintainers review each addition for relevance, accuracy, and working documentation.

Dated evidence such as an accepted connector recipe or readiness report can be linked to an entry through the catalog feed. See [CATALOG.md](CATALOG.md) for the identifier and evidence contract; evidence is only ever added through reviewed pull requests.

## Licensing

Code, configuration, machine-readable interface definitions, and test material use [Apache-2.0](LICENSES/Apache-2.0.txt). Documentation and specifications use [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Rights in contributed data use [CDLA-Permissive-2.0](https://cdla.dev/permissive-2-0/). Third-party material retains its applicable licenses and notices. [ANS Charter, section 7](https://github.com/agentnameservice/governance/blob/main/CHARTER.md#7-intellectual-property-policy)
