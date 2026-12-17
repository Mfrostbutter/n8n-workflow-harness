# @n8n/cli 0.27.0 reference

Captured 2026-11-17 from `n8n-cli --help` and per-command help at 0.27.0, the
pin and the npm `latest` tag (1.x is tagged `rc`). History: 0.22.0 cannot
export a package from n8n 2.44.x (`request/body must NOT have additional
properties`); 0.23.0 renamed two package export flags; 0.25.0 replaced the
`promotion-connection` topic with `promotion-environment` (one environment per
direction) and renamed the package import flags. This file holds for the pin
only.
Install: `npm i -g @n8n/cli` or `npx @n8n/cli@0.27.0 <command>`. Binary: `n8n-cli`
(`npx n8n-cli` only where the package is installed: the bare npm name
`n8n-cli` is an unrelated third-party package).
The 0.24.0 names (the pin for n8n 2.44 and earlier) are given where they
differ; which pin fits which instance is in `SKILL.md`. Re-checked 2026-11-29
against 2.44.2 and 3.4.1.
Zero dependencies; talks to the public API. Config resolution: flags
(`--url`, `--apiKey`) > env (`N8N_URL`, `N8N_API_KEY`) > `~/.n8n-cli/config.json`
(mode 0600, written by `n8n-cli login` or `config set-url` / `set-api-key`).

Global flags on every command: `--format table|json|id-only` (JSON when stdout
is piped), `--json`, `--jq '<filter>'` (implies JSON), `--quiet`, `--noHeader`,
`--debug` (HTTP to stderr).

## Topics

| Topic | Commands |
|---|---|
| `workflow` | `list` (`--active`, `--tag`, `--name`, `--limit`), `get <id>`, `create --file|--stdin`, `update <id> --file|--stdin`, `delete`, `activate` (publishes), `deactivate`, `tags <id>`, `transfer <id> --project` |
| `execution` | `list` (`--workflow`, `--status canceled|error|running|success|waiting`, `--limit`), `get <id> [--include-data]`, `retry`, `stop`, `delete` |
| `credential` | `list`, `get <id>` (metadata, never values), `schema <type>`, `create --type --name --data|--file|--stdin`, `delete`, `transfer --project` |
| `project` | `list`, `get`, `create --name`, `update`, `delete`, `members <id>`, `add-member --user --role`, `remove-member` |
| `tag` | `list`, `create --name`, `update`, `delete` |
| `variable` | `list`, `create --key --value`, `update`, `delete` |
| `data-table` | `list`, `get`, `create --name --columns '<json>'`, `delete`, `rows <id>`, `add-rows`, `update-rows`, `upsert-rows`, `delete-rows --ids` |
| `user` | `list`, `get` |
| `config` | `set-url`, `set-api-key`, `show` |
| `promotion-provider` | `list`, `get` (includes `publicKey`; list omits it), `create --stdin|--file`, `update` (sending `auth` replaces the credentials of every environment on it), `delete` (fails while an environment uses it), `list-repositories <id> [--search] [--limit]` and `list-branches <id> <fullPath or id> [--search] [--limit]` (GitLab providers only) |
| `promotion-environment` (0.25.0 and later, n8n 2.48 and later) | `list [--scope instance|projects] [--direction apply|promote] [--provider] [--limit]`, `get`, `create --file|--stdin`, `update`, `delete`, `connect <id>`, `disconnect <id>`, `list-changes <projectId> promote|apply [--search] [--sort name|updatedAt|status] [--order]`, `promote <id> -m <msg> [--force]`, `promote-selection`, `apply <id> [--expectedEnvironmentId --expectedBranch --expectedCommitSha]`, `apply-continue <id> --expected* [--confirmDestructiveChanges]`, `apply-selection`, `apply-selection-continue`, `list-projects <id>`, `list-missing-projects`, `create-missing-projects [--admin]`, `add-project <id> <projectId>`, `remove-project` |
| `promotion-connection` (0.20.0 to 0.24.0, n8n 2.44 and earlier) | `list [--scope instance|projects] [--provider]`, `get`, `create --file|--stdin`, `update`, `delete`, `set-config <id> promote|apply --stdin`, `delete-config <id> <direction>`, `clone <id> <direction>`, `disconnect <id> <direction>`, `list-changes <projectId> promote|apply [--search] [--sort name|updatedAt|status] [--order]`, `promote <id> -m <msg> [--force]`, `promote-selection`, `apply <id> [--expectedConfigId --expectedBranch --expectedCommitSha]`, `apply-continue`, `apply-selection`, `apply-selection-continue`, `list-projects <id>`, `add-project <id> <projectId>`, `remove-project` |
| `source-control` | `pull [--force]` |
| `package` | `export`, `import --file`, `import-selection` (all beta; Agents as well as workflows on 0.27.0) |
| `skill` | `install [--global] [--target claude-code|cursor|windsurf]` |
| top level | `audit [--categories credentials,database,nodes,filesystem,instance]`, `login`, `logout` |

Subcommand help on 0.27.0: `n8n-cli promotion-environment apply --help`
(`n8n-cli help promotion-environment apply` fails). On 0.22.0 it was the
reverse: `n8n-cli help promotion-connection apply` or the colon form.

## package export flags (0.24.0 and 0.27.0)

| Flag | Values | Note |
|---|---|---|
| `-w, --workflowId` (repeat) / `--folderId` (repeat) / `-p, --projectId` (repeat) / `--agentId` (repeat, 0.27.0) | | What to include |
| `-o, --output` | path | default `export.n8np` |
| `--includeVariableValues` | true/false | default true |
| `--includeTags` | true/false | default true |
| `--includeArchivedWorkflows` | true/false | default false |
| `--dependencyPolicy` | `fail` (default), `reference-only`, `include-in-package` | dependencies outside the selection. `--missingWorkflowDependencyPolicy` on 0.22.0 |
| `--versionPolicy` | `published-strict`, `prefer-published`, `ignore-unpublished`, `latest` (default) | which version ships. `--workflowVersionPolicy` on 0.22.0 |
| `--credentialExportPolicy` | `expression-values-only` (instance default), `no-values` | literal values never travel |

## package import flags (0.27.0; 0.24.0 names in the note)

| Flag | Values | Note |
|---|---|---|
| `--file` (required), `-p, --projectId` (default: personal project), `--folderId` | | |
| `--conflictPolicy` | `new-version` (default), `fail`, `skip` | `--workflowConflictPolicy` on 0.24.0 |
| `--publishingPolicy` | `preserve-published-state` (instance default), `match-source`, `publish-all`, `unpublish-all` | `--workflowPublishingPolicy` on 0.24.0 |
| `--idPolicy` | `source` only | new entities take the package ids, matched ones keep theirs. `--workflowIdPolicy new|source` on 0.24.0 |
| `--missingNodeTypeMode` | `fail` (instance default), `import-anyway` | `import-anyway` saves and blocks publication |
| `--projectConflictPolicy` / `--folderConflictPolicy` | `merge`, `fail`, `overwrite` | folder policy defaults to the project policy |
| `--overwriteDeletionPolicy` | `archive` (instance default), `hard-delete` | what `overwrite` does to workflows the package lacks |
| `--credentialMatchingMode` | `id-only`, `name-and-type`, `type-only` | |
| `--credentialMissingMode` | `must-preexist`, `create-stub` (instance default), `create-with-values` | `create-with-values` is 0.27.0 |
| `--credentialConflictPolicy` | `keep-existing` (instance default), `overwrite` | 0.27.0 |
| `--dataTableMatchingMode` | `by-id` | |
| `--dataTableMissingMode` | `create` (instance default), `must-preexist`, `do-nothing` | |
| `--dataTableSchemaConflictPolicy` | `keep-existing` (instance default), `fail`, and overwrite modes on 0.27.0 (read `--help` before using one) | |
| `--variableMissingMode` | `do-nothing`, `must-preexist`, `create-stub`, `create-with-value` (default) | |
| `--variableConflictPolicy` | `keep-existing` (default), `overwrite`, `fail` | |
| `--variableParentPolicy` | `project`, `global` | omit for project packages |
| `--tagMissingMode` | `create` (instance default), `do-nothing` | tags match by source id |
| `--tagConflictPolicy` | `skip` (instance default), `fail`, `rename` | |
| `--bindings` | JSON keyed by entity type, e.g. `{"credentials":{"<sourceId>":"<targetId>"}}` | applied before matching |

## promotion-environment apply

`apply ID [--expectedEnvironmentId --expectedBranch --expectedCommitSha]`.
Resets the local checkout to the configured branch tip and imports,
overwriting the instance. Workflows and folders move within their project to
match the branch; one the branch and the instance hold in different projects
is refused before any write. Exit 3 `source-changed`, exit 4 `blocked`
(bindings, access, conflicts): nothing imported in either case; `--json` lists
the blockers under `check`. `apply-continue` takes the same three flags
(required there) after the blockers are fixed, plus
`--confirmDestructiveChanges` for data table column removals and deleting team
projects the package does not hold. Requires a connected apply environment
with instance scope.
On 0.24.0: `promotion-connection apply`, `--expectedConfigId`, blockers under
`preflight`, apply direction cloned.

## promotion-environment promote

`promote ID [-m <message>] [--force]`. Exports all team projects, commits, and
pushes to the configured branch (or a new branch when
`createBranchOnPromotion` is true). Without `-m` the message is generated.
Refuses a workflow on the branch that moved to a personal project, or to
another team project while the old one exists. Requires a connected promote
environment with instance scope. API scopes: `promotions:*` (`list`, `read`, `create`, `update`, `delete`,
`connect`, `discover`, `manageProjects`, `promote`, `apply`; n8n 2.48), plus
`variable:list` when workflows reference variables.
On 0.24.0: `promotion-connection promote`, scopes `gitConnection:*`, promote
direction cloned.

## skill install

Writes the package's own `n8n-cli` skill (frontmatter `allowed-tools:
Bash(n8n-cli:*) ...`) into `.claude/skills/` (default, project), `~/.claude/skills/`
(`--global`), or the Cursor / Windsurf equivalents. It teaches the command
surface; this harness's skills add the delivery discipline around it.
