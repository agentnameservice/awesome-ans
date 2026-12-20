# Awesome ANS

A curated list of Agent Name Service (ANS) specifications, tools, implementations, and integrations.

## Contents

- [Start Here](#start-here)
- [Specifications](#specifications)
- [Reference implementations](#reference-implementations)
- [SDKs and CLI](#sdks-and-cli)
- [Integrations and gateways](#integrations-and-gateways)
- [Examples and recipes](#examples-and-recipes)
- [Project and community](#project-and-community)
- [Contributing](#contributing)

## Start Here

New to ANS? A practical path through this list:

1. **Run the reference implementations locally.** The [ANS quickstart](https://ansinfo.ai/for-developers/#ans-quickstart) registers an agent and verifies its SCITT receipt on your machine — no hosted accounts, public DNS, or production credentials required. The [Trust Index quickstart](https://ansinfo.ai/for-developers/#ans-trust-index-quickstart) scores a set of sample agents and explains how each score was reached.
2. **Install the CLI or choose an SDK.** `ans-cli` covers registration, discovery, certificate management, and Transparency Log queries without writing application code:

   ```bash
   # macOS / Linux
   brew install agentnameservice/ans/ans-cli
   ```

   ```powershell
   # Windows (PowerShell)
   scoop bucket add ans https://github.com/agentnameservice/scoop-ans
   scoop install ans/ans-cli
   ```

   See the [CLI quickstart](https://github.com/agentnameservice/ans-sdk-go#cli-quickstart) for authentication, release archives, `go install`, and building from source.
3. **Build verification into the request path.** Use the SDK verification APIs or a gateway verifier so the peer's identity is checked before your application acts. Adding a verification tool to an agent's tool list alone does not enforce anything; the examples below show how working integrations wire verification in.
4. **Share your integration.** Contribute a reproducible connector recipe to [ans-connectors](https://github.com/agentnameservice/ans-connectors) and propose your project for listing here. See [Contributing](CONTRIBUTING.md).

This repository is a discovery catalog, not an installer. Follow each linked project's own setup instructions, and check its documentation for the exact verification features it supports.

The machine-readable export of this list is [`catalog.json`](catalog.json), generated from the entries below. [CATALOG.md](CATALOG.md) documents the feed schema, the stable identifier contract, and how dated evidence is linked to entries.

## Specifications

- [ans-spec](https://github.com/agentnameservice/ans-spec) - ANS protocol specifications based on the IETF ANS draft, covering registration, discovery, transparency, and verification.
- [DNS-AID discovery profile](https://github.com/agentnameservice/ans-spec/blob/spec-v0.1/spec/discovery-profiles/ans-dnsaid.md) - Discovery profile aligning ANS endpoint discovery with DNS-AID SVCB records.
- [trust-index-spec](https://github.com/agentnameservice/trust-index-spec) - Specification for the ANS Trust Index, its five scoring dimensions, and evaluation formats.

## Reference implementations

- [agent-trust-discovery](https://github.com/agentnameservice/agent-trust-discovery) - Go reference implementation of the ANS Trust Index, indexing registered agents and serving explainable trust evaluations through a search API.
- [ans](https://github.com/agentnameservice/ans) - Reference implementation of the ANS Registration Authority, Transparency Log, and offline verifier in Go, with a runnable local demo.

## SDKs and CLI

- [ans-sdk-go](https://github.com/agentnameservice/ans-sdk-go) - Go SDK for ANS: registry and transparency clients, verification, and the `ans-cli` command-line tool.
- [ans-sdk-java](https://github.com/agentnameservice/ans-sdk-java) - Java SDK for ANS: registration, discovery, cryptography, and agent client modules.
- [ans-sdk-rust](https://github.com/agentnameservice/ans-sdk-rust) - Rust SDK for ANS: API clients, shared types, and verification libraries with rustls support.

## Integrations and gateways

- [ans-gateway-auth](https://github.com/agentnameservice/ans-gateway-auth) - ANS-6 Method B proof-of-possession authentication for agentgateway and Agent Router through Envoy ext_authz, with deployment recipes and end-to-end suites.
- [ans-openshell](https://github.com/agentnameservice/ans-openshell) - Research preview adding ANS identity to agents running in NVIDIA OpenShell, with signing middleware and destination registration checks outside the sandbox.

## Examples and recipes

- [ans-connectors](https://github.com/agentnameservice/ans-connectors) - Connector recipes, templates, and validation tooling for integrating ANS into other tools and platforms.
- [Java protocol examples](https://github.com/agentnameservice/ans-sdk-java/tree/main/ans-sdk-agent-client/examples) - A2A, MCP, and HTTP client examples using the Java SDK's verification support.
- [Rust MCP client example](https://github.com/agentnameservice/ans-sdk-rust/blob/main/crates/ans-verify/examples/mcp_mtls_client.rs) - MCP client example using the Rust SDK's verification support.

## Project and community

- [ans-repo-template](https://github.com/agentnameservice/ans-repo-template) - Starter files and shared workflows for new ANS repositories.
- [ans-site](https://github.com/agentnameservice/ans-site) - Source for ansinfo.ai, the ANS community website and documentation.
- [governance](https://github.com/agentnameservice/governance) - Project charter, governance documents, and confirmed maintainer rosters.

## Contributing

To suggest a resource — including clients, gateways, security/verification tools, skills, templates, or documented integrations — open a pull request adding one line in the right section with a short description of how it uses ANS. Entries linking to a path inside another listed repository become child entries in the catalog feed rather than independent projects. See [Contributing](CONTRIBUTING.md) for the entry format, evidence rules, and review process.

### Submit with a coding agent

If you use a coding agent in your repository, paste this prompt to prepare a pull request:

```text
Read https://github.com/agentnameservice/awesome-ans/blob/main/CONTRIBUTING.md and README.md.
Add one alphabetical entry for this repository in the matching section of README.md
(`- [Name](https://github.com/owner/repo) - One-line description ending with a period.`),
run `python3 scripts/generate_catalog.py` and `python3 scripts/generate_catalog.py --check`,
and show me the diff before opening a pull request to agentnameservice/awesome-ans.
```

### README badge

Once your project is listed, you can link back to Awesome ANS from your repository's README:

```markdown
[![Listed in Awesome ANS](https://ansinfo.ai/badges/awesome-ans.svg)](https://github.com/agentnameservice/awesome-ans)
```

A per-repository badge is also generated automatically from `catalog.json` at `https://ansinfo.ai/badges/<owner>/<repo>.svg` once published on `ansinfo.ai`.
