# Changelog

## 2026-12-17

Skill and toolkit work from the last four weeks of field use, merged in.

- **Two new skills.** `n8n-native-nodes-first`: the node ladder (dedicated
  node, HTTP Request on a predefined credential, native transform, Code, a
  community node only with a recorded exception) and the exception record in
  the workflow JSON or `deploy/node-policy.json`. `n8n-version-testbed`: a
  throwaway n8n of an exact version on Podman or Docker, a labelled run on it,
  node types per version, the 2.x to 3.x workflow check. 28 skills.
- **`scripts/node-policy.sh`**, Node built-ins only: a community node without
  an exception, an HTTP Request to a host a native node covers, an HTTP call
  from a Code node. `deploy.sh` runs it as a gate after `validate`, and the
  guard asks before an MCP write that carries a community node type.
  AGENTS.md rule 10.
- **n8n 3.x.** `n8n-upgrade-plan/V3.md` (the 2.x to 3.x plan), and every
  skill re-checked against throwaway 2.44.2 and 3.4.1 instances on
  2026-11-29. On 2.x and 3.x an editor Save is a draft and only Publish goes
  live; a public API `PUT` on an active workflow is live at once (the old
  activation-cache text was 1.x). `/activate` on a sub-workflow-only trigger
  works there. A Code task stops after `N8N_RUNNERS_TASK_TIMEOUT` (60 s on 3,
  300 s before).
- **Promotions: the CLI pin is per instance.** `/promotions/connections` on
  2.44.2 (`@n8n/cli` 0.24.0), `/promotions/environments` on 2.48.6 and 3.4.1
  (0.27.0); `package import` from one CLI is rejected by the other line. The
  skill keeps the 2.48.6 round trip and adds the 2.44 command map and a
  hotfix section: an urgent fix runs every step of the agreed path.
- **Ten vendored pack skills carry local corrections** from those runs;
  `ATTRIBUTION.md` lists them and says what a refresh does to them.
- `n8n-gotchas`: a seed Set node that multiplies with every table it follows,
  version notes on inline object literals, re-check results, and the probe
  scripts behind them. `n8n-workflow-map`: rows compacted on the map,
  `--source-prefix`, sentence-boundary cuts.

## 2026-11-19

- Tested on n8n 2.48.6 with `@n8n/cli` 0.27.0: `package export` works for a
  workflow and a project, the promotion routes answer. The API scopes for
  promotions are `promotions:*`, not `gitConnection:*` as the skill said; a
  key without them gets `403 Forbidden`. Skill, reference and
  troubleshooting corrected.
- Promotion round trip run on the same pair against a GitHub repository:
  provider, two environments, `connect`, `list-changes`, `promote-selection`,
  `apply-selection` pinned to the reviewed SHA (exit 0, and exit 3 on a stale
  SHA; the apply restored a changed workflow to the promoted version). A
  `projects`-scoped promote environment cannot promote on 2.48.6; an
  instance-scoped one with `promote-selection` does. The skill says which
  commands were run and which are still from help only, and documents the
  repository layout. `deploy.sh` create and update also verified there.

## 2026-11-17

- **`@n8n/cli` pin moves from 0.24.0 to 0.27.0**, the npm `latest` tag (1.x
  is tagged `rc`). The `n8n-promotion-pipeline` skill and its
  `CLI_REFERENCE.md` are rewritten from `--help` at the pin: the
  `promotion-connection` topic is `promotion-environment`, one environment
  per direction (`create`, `connect`, `update` with `settings`) replaces a
  connection with two configs (`clone`, `set-config`), `--expectedConfigId`
  is `--expectedEnvironmentId`, and the package import flags are
  `--conflictPolicy`, `--publishingPolicy`, `--idPolicy`. New at the pin:
  `list-missing-projects`, `create-missing-projects`, GitLab
  `list-repositories` and `list-branches`, `--credentialConflictPolicy`,
  Agents in packages. The promotion commands are documented from the CLI's
  help and bundled skill, not from a run against a licensed instance.
- **The CLI has to match the instance, in both directions.** Tested against
  n8n 2.35.5: `package export` works with 0.14.0 and 0.15.0 and fails with
  0.16.0 through 0.27.0 (`request/body must NOT have additional properties`),
  the same error 0.22.0 gives against 2.44.6. The promotion routes are 404
  there. The skill and a new troubleshooting entry carry the table and say to
  pin per engagement; 0.27.0 is the default for a current instance.
- **The guard matches `npx @n8n/cli[@version] ...`** as well as `n8n-cli ...`.
  The skill recommended the first spelling and the guard only saw the second,
  so a promotion apply typed that way was not asked about.
- **`npx n8n-cli` without `npm ci` downloads an unrelated package.** The bare
  npm name `n8n-cli` belongs to a third party. The skill, the reference and
  the maintenance page now say to run it after `npm ci` or as
  `npx @n8n/cli@<pin>`.

## 2026-11-16

Four reports from a team running the harness on Claude Code in WSL against
n8n 2.44.6 community edition containers, each reproduced on a local 2.44.6
container before the change.

- **`@n8n/cli` 0.22.0 cannot export a package from n8n 2.44.x**
  (`request/body must NOT have additional properties`). Pin moved to 0.24.0,
  the newest release that keeps the `promotion-connection` commands and the
  package import flags the `n8n-promotion-pipeline` skill documents; 0.23.0
  through 1.2.1 all export cleanly, but 0.25.0 renames `promotion-connection`
  to `promotion-environment` and the import flags, which needs a skill pass
  before the pin moves again. Two package export flags did rename at 0.23
  (`--dependencyPolicy`, `--versionPolicy`); skill and reference updated. The
  guard asks on both `promotion-connection` and `promotion-environment`.
- **`deploy.sh` was referenced but did not ship.** `scripts/deploy.mjs` and
  its wrapper now exist: validate and lint gates, create or update by id or
  name, placement, read-back compared with the file, `--confirm` outside dev,
  `--dry-run`. Eight tests. The enterprise doc and the promotion skill say
  what a community edition instance does, which has no promotions,
  environments, team projects or folders over the public API.
- **`export-all` on an instance with no workflows** was an error. It is exit 0
  with `0 workflows on <url>: nothing to export`; unreachable and rejected-key
  stay exit 2. Tests for both.
- **Folder warnings repeated on every run** on community edition. The toolkit
  learns once per instance (a day, OS temp dir) that the folder routes answer
  403 or 404, says so once, and stops asking. `organize place` and `deploy`
  then stop with the decision named, or place tags only when
  `N8N_PLACEMENT_FOLDERS=skip` is set for that instance; where folders exist
  nothing changes. `audit` tolerates a 403 on `/projects`.
- Node 24 is the floor everywhere (`engines`, setup scripts, preflight,
  `doctor`, docs); it was documented as 20+ while Windows already needed 24.
- `NODE_USE_SYSTEM_CA=1` documented beside `NODE_EXTRA_CA_CERTS` as the other
  way to trust a self-signed or corporate CA, both process-start variables;
  `doctor` and the network hint name both.
- `doctor` on an instance with no workflows says so and no longer asks for an
  export; the setup and troubleshooting pages say there is nothing to commit.
- WSL with VS Code attached: `.env` changes do not reach the Claude Code
  extension until the VS Code Server restarts. Documented as reported, not
  yet reproduced by the maintainers.

## 2026-10-25

VS Code + Copilot, verified by hand on Windows (VS Code 1.143.1, Copilot Chat
0.71.0) against the 2026-10-22 release. Four more defects, all in the Copilot
path.

- **The guard let a delete through.** Copilot names MCP tools
  `<server>-<tool>` (`n8n-n8n_delete_workflow`); the guard only matched `__`
  separators, fell open, and a workflow was deleted. The deny and ask
  patterns accept `-`, the `preMcpToolCall` shape (`serverName`, bare
  `toolName`, `arguments`) is parsed, a batched `toolCalls` list is decided
  strictest-wins, and `.github/hooks/n8n-guard.json` registers
  `preMcpToolCall` as well. Verified live: the forced call comes back as
  `Denied by preToolUse hook: Archive, do not delete ...`. Three new tests.
- **No MCP server could start in VS Code.** Copilot refuses the
  `${input:...}` prompts the generated `.vscode/mcp.json` relied on ("Input
  and command variables are not supported by the Copilot harness"), and VS
  Code now reads `.mcp.json` itself, so it loaded every server twice and
  dropped tools past the model's 128-tool limit. `.vscode/mcp.json` is gone;
  `.mcp.json` uses plain `${VAR}`, which Claude Code and VS Code both expand
  from the environment. Launch VS Code from the shell that exported `.env`.
- **`n8n-official` disabled every Copilot server.** Copilot validates each
  `url` as written and `${N8N_API_URL}/mcp-server/http` fails that check for
  the whole file (`session.mcp.listConfigured failed: Invalid url`). The
  server moved to `.mcp.official.json`: merged into the Cursor and Codex
  outputs by the generator, added by hand in Claude Code (`claude mcp add`)
  and VS Code (MCP: Add Server). The preflight fails on a variable-built url
  in `.mcp.json` and on a leftover `.vscode/mcp.json`.
- **Unset `${VAR}`.** Claude Code passes the placeholder through literally
  when the variable is unset. `scripts/mcp-server.mjs` scrubs such values
  (`scrubPlaceholders` in `lib.mjs`) so docs mode still works.
- **Skill gate (issue #6).** A Copilot build on Windows ignored a rule the
  team had added to `n8n-code-javascript`; the model never loaded the skill.
  The guard now records skill loads per session (Skill tool, or a read of a
  `SKILL.md`) and refuses a workflow write carrying a Code, Code Tool or AI
  Agent node until the owning skill was loaded, naming it. On where the hook
  sees skill loads (Claude Code, Codex, Copilot); `N8N_GUARD_SKILL_GATE=0`
  turns it off. The Claude Code guard matcher widened to every tool so the
  loads reach it. `lint-workflow --require-code-comment` makes the reporter's
  convention checkable at promotion. Copilot also gets the session-start
  contract injection (`sessionStart` in `n8n-guard.json`).
- Smaller: the "Start a build" recipe asks `get_node` at `standard` detail
  (`minimal` carries no `typeVersion`); AGENTS.md rule 6 says the API key never
  goes into a shell command the agent composes itself (observed: Copilot tried
  to `Invoke-RestMethod` with it after a tag call failed); 09-TROUBLESHOOTING
  gains a Copilot section (servers show Error until the first message; the
  128-tool warning; the invalid-url failure); 11-EDITORS describes the
  verified path and that the Claude Code hooks VS Code offers to enable fire
  for shell commands only.

## 2026-10-22

Windows, VS Code + Copilot, corporate proxies. Everything reproduced on a
Windows 11 clone before it was fixed.

- **Skills on Windows.** A default checkout (`core.symlinks=false`) turns the
  25 committed `.claude/skills/` symlinks into text files and Claude Code loads
  no project skills. `gen-agent-configs.mjs` now copies on Windows by default
  (`--link` to opt out), marks the symlink entries `skip-worktree` (clean
  status) and `.gitignore` excludes the copies' contents (`git add -A` never
  stages them; skip-worktree alone does not prevent that). CI asserts every
  tracked entry under `.claude/skills/` is still a symlink. `setup.ps1` runs
  the generator, installs the pinned n8n-mcp,
  wires the textconv and runs the preflight, matching `setup.sh`.
- **Hooks are Node.** `session-start.sh` and `pre-n8n-write.sh` became
  `.mjs`, registered as `node .claude/hooks/<name>.mjs` with repo-relative
  paths. No bash, no `$CLAUDE_PROJECT_DIR`, so the same file is harmless when
  VS Code loads it.
- **Copilot guard.** `.github/hooks/n8n-guard.json` uses the cross-platform
  `command` key (Copilot picks `bash` or `powershell` from it). The guard
  answers Copilot with `{"permissionDecision": "deny" | "ask", ...}` on
  stdout and exit 0; a non-zero exit is a plain error there. Copilot can ask,
  so it does. Tested in `tests/guard.test.mjs`.
- **SSRF guard.** n8n-mcp 2.94 refuses loopback and RFC1918 instance URLs in
  its default `strict` mode; every `n8n_*` call returned
  `SSRF protection: Private IP addresses not allowed` against an on-prem
  instance while the toolkit passed. `scripts/mcp-server.mjs` defaults
  `WEBHOOK_SECURITY_MODE=permissive`, `.mcp.json` passes it through, `doctor`
  prints the mode and fails when it would block the configured URL.
- **doctor.** Used `??` on the per-environment lookup, so a template `.env`
  with blank `N8N_API_URL_DEV=` lines made `doctor dev` fail with the active
  pair exported. Now `||`, and `loadEnv` treats a blank value as unset.
  Status-0 errors carry the cause code (`ECONNREFUSED`,
  `DEPTH_ZERO_SELF_SIGNED_CERT`) instead of `fetch failed`, and doctor prints
  the matching fix: `NODE_EXTRA_CA_CERTS` for TLS inspection,
  `NODE_USE_ENV_PROXY=1` for a proxy, never `NODE_TLS_REJECT_UNAUTHORIZED=0`
  (which it now fails on). It also lists the proxy variables in force, names
  and lengths only.
- **Exit codes on Windows.** `fail()` and the `organize` / `secret-map`
  entrypoints called `process.exit()` right after a fetch; on Windows that
  fast-fails with a libuv assertion (exit 3221226505) and 12 tests failed.
  `fail()` now throws an `ExitSignal` and sets `process.exitCode`; the scripts
  end on their own.
- **Context budget.** `AGENTS.md` and the prompt recipes say which tool forms
  to prefer, with measured sizes (`search_templates` default ~115 KB,
  `get_node` full on HTTP Request ~54 KB, `minimal` under 400 bytes).
- **Node 24 on Windows.** `isolated-vm` (via `@n8n/expression-runtime`) ships prebuilds
  for Node 24 only; on 20/22 `npm ci` compiles it and fails without Visual
  Studio Build Tools. `setup.ps1` and `setup.sh` say so before installing,
  docs 02/09/11 carry it, CI tests on Node 24.
- `secret-map`: `N8N_INFISICAL_CLI` names the Infisical CLI when it is not
  `infisical` on PATH; a `.js`/`.cjs`/`.mjs` path runs under Node. The test
  fake uses it, since Windows cannot spawn a shebang script, and the test's
  PATH now uses the platform delimiter.
- Docs: 02 (Windows, proxy, private addresses), 09 (SSRF, proxy, Windows),
  11 (Windows section, Copilot asks). `tests/network.test.mjs`. CI runs the
  test suite on Ubuntu and Windows.

## 2026-10-23

Canvas and maps. The canvas is documented from a spec, and the JSON draws its own diagram.

- `n8n-canvas-docs` replaced with the zone-board version: a zone spec you write,
  `scripts/zone_layout.py` sizes and tiles the stickies by rule,
  `scripts/layout_check.py` is the gate (`RESULT: ok`), `scripts/shoot.js`
  screenshots the canvas headless (playwright-core plus a local Chromium).
- New skill `n8n-workflow-map` (26 skills, eleven original):
  `scripts/workflow-map.py` (stdlib Python) turns exported workflow JSON plus
  the zone stickies into Figma Plugin API scripts the Figma MCP runs: a
  workflow map per page and a hand-modelled architecture page.
- README, docs 02, 04, 06, `refresh-skills.sh` originals list.

## 2026-10-19 (c)

Credential mapping. Every credential on an instance traces to a named secret.

- New skill `n8n-credential-mapping` (25 skills, ten original): the committed
  secret map, the three homes a value can have, creating credentials from the
  secret manager without a value reaching the terminal, rotation without a
  value-update endpoint, verifying, reading back.
- `scripts/secret-map.mjs` (`./scripts/secret-map.sh`): `check`, `sync`,
  `rotate`, `verify`, `ids` over `deploy/secret-map.<env>.json` (committed)
  and `deploy/creds.<env>.json` (ids, gitignored). Output scrubbed against
  resolved values. `tests/secret-map.test.mjs` runs it against a fake API and
  a fake `infisical` on `PATH`, asserting no value reaches the output.
- `deploy/secret-map.example.json`; `AGENTS.md` non-negotiable 6 and the
  toolkit row; `npm run secrets:verify`; docs 04, 06, 08, 12.

## 2026-10-19 (b)

Placement. Every workflow is tagged, in a project and in a folder, and the
credentials and data tables it binds live in the same project.

- New skill `n8n-project-organization` (24 skills, nine original): the
  placement declared in the JSON, the organize tool, credentials and data
  tables following a workflow into a project, reading placement back from an
  API that is mostly write-only, retrofitting a grown instance.
- `scripts/organize.mjs` (`./scripts/organize.sh`): `audit`, `place`,
  `credentials`, `tables`, `project`. Node built-ins only; `tests/organize.test.mjs`
  runs it against a fake public API.
- `lint-workflow --require-placement` fails a file without `project` and
  `folder`; `npm run lint` and both CI templates pass it. `export-all` now
  writes the workflow `id` and keeps `project` and `folder` from the file it
  replaces, so an export does not strip the placement.
- The guard asks before `organize credentials --force`, which takes a
  credential away from every workflow outside the destination.
- `AGENTS.md` non-negotiable 9 and the toolkit row; `organize place` in the
  working order. `n8n-gotchas` refreshed with eight entries, including the
  post-transfer runtime failure.

## 2026-10-19

Enterprise delivery. One contract for every agent, the official n8n MCP server
alongside the community one, a promotion pipeline over the official CLI, and a
guard that works in every editor that runs hooks.

- `AGENTS.md` is the contract; `CLAUDE.md` is `@AGENTS.md` plus a Claude-only
  section. Replaces the generated `.github/copilot-instructions.md`,
  `.cursor/rules/` and `.windsurf/rules/` copies, since Codex, Cursor, Copilot,
  Devin, Junie and Claude Code all read `AGENTS.md` natively.
- Skills move to `.agents/skills/` (23, up from 20) and are linked into
  `.claude/skills/` by `scripts/gen-agent-configs.mjs`, which also fans
  `.mcp.json` out to `.vscode/mcp.json`, `.cursor/mcp.json` and
  `.codex/config.toml`. `npm run gen:agents` / `check:agents` replace
  `gen:editors` / `check:editors`.
- New skills: `n8n-promotion-pipeline` (n8n Promotions over `@n8n/cli`),
  `n8n-workflow-as-code` (`@n8n/workflow-sdk`), `n8n-upgrade-plan`.
  `n8n-enterprise-delivery` rewritten for Promotions versus source control.
- Third MCP server `n8n-official`: the instance's own `/mcp-server/http`, for
  the Workflow SDK build loop, version history, publish, Agents and data tables.
  `N8N_MCP_ACCESS_TOKEN` in `.env.example`.
- `n8n-mcp` 2.73.0 → 2.94.3 (2.73 cannot write to n8n ≥ 2.36); telemetry
  disabled in every config. `@n8n/cli` 0.22.0 and `@n8n/workflow-sdk` 0.36.5
  pinned.
- Toolkit: `lint-workflow` (promotion lint and the credentials/variables
  manifest), `wf-diff`, `wf-textconv` (wired as the git textconv by `setup.sh`),
  `node-inventory`. `drift-check` names what differs per workflow.
- `scripts/guard-pre-tool.mjs`: denies delete tools and commands, asks before a
  deploy or promotion to staging or prod, a `source-control pull`, a CLI
  activate, or any workflow write while `N8N_API_URL` is the prod URL. Wired
  for Claude Code, Codex, Cursor, Copilot and Devin. Tested in the Claude Code
  shape.
- CI templates for GitHub and GitLab: validate and lint on push, drift on a
  schedule. `docs/12-ENTERPRISE.md` and `docs/managed-settings.example.json`.
- n8n-skills refreshed to v1.35.0 (upstream 19cd793).

## 2026-08-25 (c)

Editor support beyond Claude Code. The engine is a standard MCP server, so the
schemas and validation were always portable; what was missing was the config and
the guidance layer for other clients.

- `.vscode/mcp.json` for VS Code + GitHub Copilot. Uses the `servers` key (VS
  Code differs from every other client here) and an `inputs` block, so VS Code
  prompts for the instance URL and API key and stores them itself. `verify-setup`
  now checks both files use the key their editor actually expects, since the
  wrong one is silently ignored.
- `.cursor/mcp.json` for Cursor.
- `scripts/gen-editor-configs.mjs` (`npm run gen:editors`) generates `AGENTS.md`,
  `.github/copilot-instructions.md`, `.cursor/rules/n8n-harness.mdc`, and
  `.windsurf/rules/n8n-harness.md` from **one source**: the contract in
  `CLAUDE.md` plus the frontmatter of every installed skill. Four editors want
  the same rules in four formats; this stops them becoming four copies that
  drift. `npm run check:editors` exits 1 when stale, and `verify-setup` fails on
  drift.
- The generated files carry an index of all 20 skills with their file paths and
  what each owns, which is the degradation path outside Claude Code: the agent is
  told the skills exist and where to read them, rather than loading them
  automatically.
- `docs/11-EDITORS.md`: support matrix, per-editor setup (including Windsurf and
  Codex, whose MCP config is global and needs absolute paths), how to get value
  from the skills without auto-loading, and an explicit statement of what cannot
  port — the hooks are Claude Code only.
- README, docs index, and the AI setup prompt are now editor-agnostic.

Fixed in the generator's frontmatter parser: five skills declare `description`
as a YAML folded block scalar (`>-`), and a naive line match produced the
literal `>-` as the description. It now handles block and plain scalars, so all
20 routing entries are correct.

## 2026-08-25 (b)

n8n-mcp promoted from an implicit runtime download to a first-class pinned
dependency. It is the component that makes builds and validation correct, so it
is now installed, version-locked, and verified rather than assumed.

- `package.json` pins `n8n-mcp: 2.73.0`; `package-lock.json` committed with the
  resolved URL and `sha512` integrity hash for it and all 122 transitive
  packages. `npm ci` reproduces the install byte for byte.
- `.mcp.json` now launches the local install through `scripts/mcp-server.mjs`,
  which resolves the package relative to its own path (so the client's working
  directory is irrelevant) and prints an actionable message if `npm ci` was
  skipped, instead of a bare `ENOENT`.
- `scripts/mcp-smoke.mjs` (`npm run smoke`): completes a real MCP `initialize`
  and `tools/list` against the server, asserts all 7 documentation tools, and
  with credentials exported asserts the 18 `n8n_*` instance tools appeared.
  Distinguishes "server broken" (exit 2) from "server answered wrong" (exit 1).
- `scripts/vendor-mcp.sh`: packs a warmed npm cache plus the tarball for
  `npm ci --offline`, for networks with no registry access. `setup.sh` uses
  `vendor/npm-cache` automatically when present.
- `.mcp.npx.json`: fallback config for anyone who cannot run `npm ci`.
- `setup.sh` installs the pinned server; `verify-setup.sh` grew a dedicated
  n8n-mcp section (pin vs installed version, the `data/nodes.db` node database,
  launcher, live handshake) and a `--fast` flag to skip the handshake. 19 checks
  to 25.
- `npm run` scripts for setup, verify, smoke, test, doctor, drift, export.
- Docs: `03-MCP-SERVERS.md` leads with n8n-mcp and documents five install paths
  (pinned local, air-gapped, npx, Docker, from source). README, quickstart,
  setup, toolkit, troubleshooting, maintenance, ATTRIBUTION, CLAUDE.md, and the
  AI setup prompt all updated to match.

Corrected: the tool counts were taken from the server's own
`tools_documentation` output ("24 tools"), which does not count
`tools_documentation` itself. Measured over the wire, the server exposes **7**
tools without credentials and **25** with. Docs now cite the measured numbers,
and `npm run smoke` prints them.

## 2026-08-25 (a)

Initial release.

- 20 n8n skills, project-scoped in `.claude/skills/`: 15 vendored from
  `czlonkowski/n8n-skills`, 5 original to this harness.
- Both MCP servers wired in `.mcp.json`, pinned to `n8n-mcp@2.73.0`:
  `n8n-docs` (no credentials) and `n8n` (managed, instance access).
- `CLAUDE.md` operating contract, loaded automatically.
- `AI_SETUP_PROMPT.md`: paste-in prompt that sets up and verifies the harness
  end to end, including a disposable probe workflow.
- Hook layer replacing the upstream plugin's enforcement: `SessionStart`
  contract injection and `PreToolUse` reminders on instance-mutating tools.
  Both fail open.
- Toolkit (`doctor`, `health-check`, `drift-check`, `export-all`, `validate`),
  Node built-ins only, plus `verify-setup` (offline preflight) and
  `refresh-skills` (re-vendor from upstream).
- 44 tests, including integration tests against a fake n8n API server.
- Ten documentation files under `docs/`.
- `setup.sh` and `setup.ps1` for a fresh clone.

Fixed in the inherited toolkit: `export-all` wrote a `staging`
export into `workflows/dev/` while logging `workflows/staging/`, so a staging
export followed by `drift-check staging` failed on a missing directory.
