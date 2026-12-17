# Attribution

This harness stands on open-source work by others. Keep this file, and the
credit in it, when the repo or the skills are copied, shared, or quoted.

## n8n-mcp and the n8n-skills pack

**n8n-mcp is the component this harness is built around.** Every node schema,
every validation result, and every template comes from it. It is pinned in
`package.json` (`n8n-mcp: 2.94.3`), locked in `package-lock.json` with its
`sha512` integrity hash, and installed into `node_modules/` by `npm ci` — so it
is a reviewed, auditable dependency rather than a runtime download.

Fifteen of the twenty-eight skills in `.agents/skills/` are the **n8n-skills** pack
(v1.35.0, upstream commit 19cd793, refreshed 2026-10-19).
Both projects are by **Romuald Członkowski**, both MIT licensed:

| Component | Upstream | License |
|---|---|---|
| `n8n-mcp` (the `n8n-docs` and `n8n` servers) | https://github.com/czlonkowski/n8n-mcp | MIT |
| `n8n-skills` (15 vendored skills) | https://github.com/czlonkowski/n8n-skills | MIT |

`@n8n/cli` and `@n8n/workflow-sdk` are n8n GmbH packages (Sustainable Use
License), pinned in `package.json` for the promotion pipeline and the
workflow-as-code skill.

Full license texts in [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).

`node_modules/` is gitignored, so this repository does not redistribute
n8n-mcp's code: it declares a dependency on it, and npm fetches it from the
registry. `./scripts/vendor-mcp.sh` can pack it for air-gapped installation, and
if you commit that output you *are* redistributing it — which MIT permits, with
the licence and copyright notice retained. Keep
[THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) intact if you do.

The fifteen vendored skills:

`using-n8n-mcp-skills` (router), `n8n-mcp-tools-expert`,
`n8n-workflow-patterns`, `n8n-node-configuration`, `n8n-expression-syntax`,
`n8n-validation-expert`, `n8n-code-javascript`, `n8n-code-python`,
`n8n-code-tool`, `n8n-agents`, `n8n-binary-and-data`, `n8n-error-handling`,
`n8n-multi-instance`, `n8n-self-hosting`, `n8n-subworkflows`.

**Local corrections (2026-12-17).** Ten of them carry corrections from runs on
throwaway n8n 2.44.2 and 3.4.1 instances (2026-11-29): `n8n-workflow-patterns`,
`n8n-node-configuration`, `n8n-expression-syntax`, `n8n-validation-expert`,
`n8n-code-javascript`, `n8n-agents`, `n8n-binary-and-data`,
`n8n-error-handling`, `n8n-self-hosting`, `n8n-subworkflows`. Each correction
names the versions it was checked on. The corrections are this harness's, not
the pack author's; the credit and the link above stay on these files. The other
five are as upstream ships them.

**Why they are vendored rather than installed.** Upstream ships this pack as a
Claude Code plugin (`/plugin install czlonkowski/n8n-skills`), which is the
better path when you have plugin-marketplace access and want to track upstream.
This repo vendors instead so it clones and runs with no marketplace access, no
plugin approval, and no network beyond npm. If you can use the plugin, do:
see [docs/10-MAINTENANCE.md](docs/10-MAINTENANCE.md).

**A refresh drops the corrections.** `./scripts/refresh-skills.sh` replaces
the vendored skills wholesale. Before a refresh, diff each corrected directory
against the new upstream copy: keep upstream where it already fixed the point,
re-apply the correction where it did not. Corrections that hold are worth
sending upstream as a pull request.

If you sponsor tools you depend on: https://github.com/sponsors/czlonkowski

## Skills original to this harness

Thirteen skills are written from field experience delivering n8n to enterprise
customers, and have no upstream equivalent:

| Skill | Covers |
|---|---|
| `n8n-instance-ops` | Deploying to a live instance: activation cache, API allowlist, export/import, webhook reachability, encryption key |
| `n8n-enterprise-delivery` | Environments and source control, RBAC, external secrets, scaling, licensing and air-gap, multi-tenancy, promotion |
| `n8n-node-dev` | Custom node packaging and distribution, the every-worker rule, air-gapped install, verified nodes |
| `n8n-gotchas` | Field-discovered behaviors that report success and do nothing |
| `n8n-canvas-docs` | Sticky notes and canvas groups, sizing math, layout checker (adapted) |
| `n8n-promotion-pipeline` | n8n Promotions over `@n8n/cli`: providers, connections, reviewed-commit apply, exit codes |
| `n8n-workflow-as-code` | `@n8n/workflow-sdk`: JSON to code and back, offline validation, Mermaid |
| `n8n-upgrade-plan` | Node inventory, typeVersion gaps, the plan for an instance upgrade |
| `n8n-project-organization` | Projects, folders, tags and credential ownership: the placement in the JSON, `organize.sh`, credentials and data tables following a workflow |
| `n8n-credential-mapping` | Which secret feeds which credential per environment: the committed secret map, `secret-map.sh`, the id ledger, rotation, verify |
| `n8n-native-nodes-first` | The node ladder (dedicated node, HTTP Request on a credential, native transform, Code, a community node with a recorded exception), `node-policy.sh`, the deploy gate and the guard prompt |
| `n8n-version-testbed` | A throwaway n8n of an exact version on Podman or Docker, a labelled run on it, node types per version, the 2.x to 3.x workflow check |
| `n8n-workflow-map` | A Figma workflow map and architecture map from exported workflow JSON |

## n8n itself

n8n is a product of n8n GmbH: https://n8n.io. This harness is not an official
n8n product and carries no warranty from n8n GmbH. n8n's own supported tooling
(instance-level MCP, the `n8n-io/skills` plugin) takes priority where it
overlaps; see [docs/03-MCP-SERVERS.md](docs/03-MCP-SERVERS.md).
