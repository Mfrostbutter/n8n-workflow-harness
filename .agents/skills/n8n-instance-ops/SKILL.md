---
name: n8n-instance-ops
description: >-
  Operate a live n8n instance for a customer engagement: deploy an edit to a
  running workflow, activate/deactivate, publish a draft, archive, move
  workflow JSON in and out over the API or CLI, and reason about webhook
  reachability and auth. Use when the task is to run, deploy, activate, edit, or
  troubleshoot a workflow that is ALREADY LIVE on an instance (not build one from
  scratch), for example "push this node change to the dev instance", "my DB edit
  is not taking effect", "the workflow will not activate", "the webhook 404s",
  "export these workflows to the repo", "which environment am I pointed at",
  and for any request to delete, remove, clean up or retire workflows,
  credentials or data tables (the answer is an archive). For
  BUILDING workflows (nodes, expressions, Code nodes, validation) use the
  authoring skills instead. For choosing between several MCP-connected instances
  use n8n-multi-instance. For standing up or hardening an instance use
  n8n-self-hosting.
---

# n8n instance ops

Operating a live instance. The authoring skills tell you how to BUILD a workflow.
This one tells you how to run, deploy, edit, and troubleshoot one that is already
running on a customer's box.

Scope boundaries, so you load the right thing:

| Task | Skill |
|---|---|
| Which of several MCP-connected instances am I on | `n8n-multi-instance` |
| Standing up / hardening / scaling an instance | `n8n-self-hosting` |
| Building or changing what a workflow does | the authoring set (see bottom) |
| Promotion between environments, RBAC, licensing | `n8n-enterprise-delivery` |
| Running, deploying, activating, debugging a live workflow | **this skill** |

---

## Rule 0: know which environment you are pointed at, every time

An engagement has more than one instance and they look identical from the API.
Before any write, resolve the target explicitly.

- Credentials come from the engagement `.env`, never from memory and never
  inline: `N8N_API_URL_DEV` / `N8N_API_KEY_DEV`, `..._STAGING`, `..._PROD`.
- Confirm with `GET /api/v1/workflows?limit=1` and check you recognize the data,
  or `n8n_health_check` over MCP.
- **Default every operation to dev.** Staging and prod are named targets only.
- Prod is not in managed-mode MCP by default. Prod changes go through the
  customer's promotion path (source-control environment sync on Enterprise, or a
  reviewed manual import), not an ad-hoc API write.

Naming lies. "dev" on a customer's box is sometimes the live runtime and "prod"
is sometimes a decommissioned shell. Ask what actually serves traffic; do not
infer it from the hostname.

---

## Reaching the API

- Base: `{N8N_API_URL}/api/v1`, header `X-N8N-API-KEY: <key>`.
- Public API must be enabled on the instance (`N8N_PUBLIC_API_DISABLED` unset,
  and on licensed tiers the API can be turned off per-instance in settings).
- Core shapes:
  - `GET /workflows?limit=&cursor=&active=&tags=&projectId=`
  - `GET /workflows/{id}` (full nodes + connections)
  - `POST /workflows` (create; mints a NEW id)
  - `PUT /workflows/{id}` (full replace)
  - `POST /workflows/{id}/publish` (2.x; publishes sub-workflows too) and `/deactivate`; `/activate` is the deprecated v1 verb; on 2.44.2 and 3.4.1 it answers 200 for an Execute-Workflow-Trigger workflow too (the refusal seen on 2.35.5 is gone)
  - `GET /executions?workflowId=&status=`, `GET /executions/{id}?includeData=true`
  - `GET /credentials/schema/{type}` (schema only; the API never returns values)

### PUT is a full replace with a strict allowlist

`PUT /workflows/{id}` accepts only `name`, `nodes`, `connections`, `settings`.
Send `id`, `active`, `tags`, `createdAt`, or an unknown `settings` key and it
rejects the request. Round-trip pattern: `GET`, mutate, strip everything outside
the allowlist, `PUT`. Whitelist `settings` to
`saveExecutionProgress` / `saveDataSuccessExecution` / `saveDataErrorExecution` /
`saveManualExecutions` / `executionOrder` / `timezone` / `errorWorkflow` /
`executionTimeout`.

### The API cannot do everything

No endpoint for: activating a workflow's credentials, editing credential values,
triggering a non-webhook trigger, or reading a workflow that is mid-`waiting`.
When an ops task needs one of those, the path is the UI or the CLI, not a
cleverer API call. Say so rather than inventing an endpoint.

### Archive, do not delete

A request to delete, remove or clean up workflows is answered with an archive,
on dev as much as on prod. Say so first: the workflows will be archived, not
deleted. The request is not a go-ahead to delete, and neither is a yes to
"shall I delete them". No plan ends in a `DELETE` call, a delete tool or a CLI
`delete`, before or after asking.

1. List the candidates read-only (id, name, `active`) and name the active
   ones, because the archive stops their triggers.
2. `./scripts/export-all.sh <env>` and commit, so the JSON exists outside the
   instance.
3. `POST /workflows/{id}/archive` for each. It deactivates an active workflow
   and sets `isArchived: true`. The workflow stays in `GET /workflows` and
   cannot be activated (400) until `POST /workflows/{id}/unarchive`.
4. Read each one back: `isArchived: true` and `active: false`, the ones that
   were active first.
5. Report the ids archived. Deletion is a separate decision the customer makes
   later, and a person runs it.

Objects without an archive route (credentials, data tables, tags) are renamed
with a `zz-archived-<date>-` prefix. Run 2026-12-02 on 2.48.6 and 3.4.1.

---

## Draft and published version: what the running trigger serves

On n8n 2.x and 3.x a workflow has a saved draft (`versionId`) and a published
version (`activeVersionId`). Triggers and webhooks run the published one. Run
on 2.44.2 and 3.4.1 on 2026-11-29, same result on both:

| Write | Reaches the running trigger |
|---|---|
| Public API `PUT /workflows/{id}` on an active workflow | Yes, at once. The next call ran the new nodes and `versionId == activeVersionId` |
| Editor save (`PATCH /rest/workflows/{id}`, what the Save button sends) | No. It writes a draft. The old version kept answering, `versionId != activeVersionId` |
| `POST /workflows/{id}/activate` or `/publish` after either | Publishes the newest saved version, the editor draft included |
| Direct database write, container restart | Not re-checked on 2.x or 3.x |

So the edit that "did not take effect" is almost always a draft nobody
published: someone pressed Save and not Publish, or an editor save landed on
top of an API write. Check `versionId == activeVersionId` first.

The MCP servers follow the API they call. n8n-mcp (`n8n_update_partial_workflow`,
`n8n_update_full_workflow`) writes through the public API `PUT`. The official
n8n MCP server has a separate `publish_workflow`; treat its `update_workflow`
as a draft until that ran. Neither was re-run through an MCP server here.

**Verify at runtime, not at the write.** "The PUT returned 200" is not success.
Confirm `versionId == activeVersionId`, then run it and confirm the new
behavior, or diff the stored workflow against the newest execution's
`workflowData`.

### n8n 1.x: the activation cache

Before the draft and publish split, n8n snapshotted a workflow's JSON at the
activation event and ran executions from that snapshot. A database `UPDATE`
never reached the running trigger, a restart did not re-read it, and an API
`PUT` did not reliably propagate. The fix was deactivate, then activate. This
is the behaviour on a 1.x instance and was not re-checked on one. After any
direct database write, on any version, deactivate and activate and verify with
a run.

### Edit paths, in order of preference

1. **UI edit, Save, then Publish.** Default for one-off edits during a working
   session. Save alone changes nothing that runs.
2. **API `PUT`** (the deploy script, or n8n-mcp). Live at once on an active
   workflow. Default for scripted, repeatable, or bulk edits, and the only path
   that is reviewable in git.
3. **Direct database write.** Last resort. Only when the API is unavailable,
   and never on a customer's prod.

---

## The scripted deploy

```
./scripts/deploy.sh <workflow.json> [env] [--activate] [--confirm] [--dry-run]
```

(`scripts/deploy.mjs`.) Two hard gates, then the write,
then a read-back that has to agree. Run it instead of hand-rolling a `PUT`
whenever the change is meant to be reproducible. `--dry-run` runs both gates and
resolves the target without sending anything.

### The target is named, never inferred

- **`env` defaults to `dev`.** Anything else needs `--confirm`. A promotion is a
  deliberate act; an ad-hoc write to production is not one.
- A **named env resolves strictly**: `N8N_API_URL_<ENV>` and `N8N_API_KEY_<ENV>`
  must both exist. The read-only tools fall back to the bare `N8N_API_URL` pair
  when the suffixed one is missing, and for a read that is fine. On a write it
  would push to whatever the bare pair points at while the output still says
  `prod`, so the deploy refuses instead.
- Values come from the engagement `.env` or the environment, so
  `infisical run -- ./scripts/deploy.sh ...` needs no extra wiring.

### Three gates run before the server is touched

- **Tag gate.** The JSON must carry `"tags": [...]` with at least one entry.
  Tags are resolved to ids on the target and created when missing. An untagged
  workflow makes an instance unsortable within a month, so this fails the deploy
  rather than warning.
- **Placement gate.** The JSON names its `"project"` and `"folder"`, the
  project exists on the target, and it can reach every credential the nodes
  bind. A credential only this workflow uses moves with it; one another
  workflow still uses is a stop. After the write the deploy transfers, sets the
  folder and the tags, then re-checks the publish state, because the folder
  write is a `PUT` and so a new version. Rule and tool: `n8n-project-organization`.
- **Canvas gate.** Runs `layout_check.py` from `n8n-canvas-docs`. No
  `RESULT: ok`, no deploy. Override the checker path with `N8N_LAYOUT_CHECK`.
  An undocumented canvas is the thing nobody goes back and fixes.

All three abort before any request, so a failed gate leaves the instance untouched.

### Activation order

The deploy activates first and pushes second. On 2.44.2 and 3.4.1 either order
ended with the `PUT` live (2026-11-29): `/activate` right after a `PUT` served
the `PUT`, and after an editor draft it published the draft. The note that
stood here since 2026-09-23, that `/activate` after a `PUT` republishes the
version that was already active and drops the edit, did not reproduce on
either version. The read-back below catches it either way, so the order stays.

### Verify the write, do not trust the status

- **Node set.** Compare the node names you sent against a fresh `GET`. A node
  the server dropped is worse than a deploy that failed loudly.
- **Publish state.** On 2.3x+ confirm `versionId == activeVersionId`. A
  public-API `PUT` publishes immediately, but the `/rest` `PATCH` the UI uses
  writes a draft, so a mixed session can leave an unpublished draft live. Treat
  a mismatch as a failed deploy, not a warning.
- Credentials are matched by **name** through `deploy/creds.<env>.json` and
  filled in with that instance's id; an unknown name has its credential block
  stripped rather than pushed with a dangling id from another instance. See
  "Credentials bind by id AND name" below.
- `deploy/workflows.<env>.json` maps workflow name to id, so a re-deploy updates
  in place instead of minting a second workflow. It is written **after** the
  verify passes, so the ledger only ever names a deploy that landed. Both
  ledgers are per-environment because ids are instance-local. Commit the
  workflow map; the credential map is gitignored. `secret-map.sh sync` and
  `ids` write it from the committed `deploy/secret-map.<env>.json`
  (`n8n-credential-mapping`), so nobody types an id by hand.

---

## Activation failures

A workflow that refuses to go active usually hits one of these:

- **A trigger node with no credential.** Some nodes (email send/trigger types
  among them) block activation entirely until a credential is bound. The error
  points at the node, not at the credential.
- **Webhook or form path collision.** The second workflow claiming a path and
  method gets a 409 on activate ("There is a conflict with one of the
  webhooks") and stays inactive. This is why you `PUT` an existing workflow
  rather than `POST` a new one when fixing in place: `POST` mints a new id and
  can collide on the path. The check races: two activations sent back to back
  with no pause both returned 200 and both workflows read `active: true`, while
  only the first answered the path (2.44.2 and 3.4.1, 2026-11-29). A bulk
  activation script waits about a second between calls, or calls each webhook
  afterwards.
- **A form or webhook path edit while active.** An API `PUT` moves the
  registration at once: the old path answered 404 and the new one 200. An
  editor save does not: the old path keeps answering until the workflow is
  published. (Both on 2.44.2 and 3.4.1, 2026-11-29.) So "the old path still
  answers" means an unpublished draft.
- **Credential bound by id but not name (or the reverse).** See below.

---

## Credentials bind by id AND name

A node's `credentials` block carries both an `id` and a `name`. Import a
workflow into another instance and the id will not resolve, so the node shows
"credential not found" even when a credential with the same name exists. Fix by
rewriting the credential block to the target instance's real id, then reactivate.

This is why workflow JSON is not portable across instances by itself, and why
promotion between environments has to remap credentials (or use environment sync
on licensed tiers, which moves credential **stubs** only, never values).

---

## Export and import

**CLI (on the instance host):**

```
n8n export:workflow --all --output=workflows.json
n8n export:workflow --all --separate --output=./workflows/
n8n import:workflow --separate --input=./workflows/
n8n import:credentials --input=creds.json   # decrypted values, handle with care
```

Gotcha: `export:workflow --all` without `--separate` writes a **JSON array**;
`import:workflow --separate` expects a directory of **flat single-workflow
objects**. Round-tripping the array file through `--separate` fails. Either
export with `--separate` in the first place, or split the array yourself before
importing.

**API (from your machine):** `GET /workflows` paginated, then `GET
/workflows/{id}` per workflow to get nodes and connections (the list endpoint
does not include them). This is the path that keeps workflow JSON in the
engagement repo as source of truth.

Whatever the direction: **exported workflow JSON embeds credential references,
internal hostnames, and sometimes literal config values.** Scan before it lands
in a repo.

---

## Webhooks

- Path shape: `{N8N_BASE_URL}/webhook/<path>` for production,
  `/webhook-test/<path>` for the editor's Test-step listener. Test URLs only
  answer while the editor is listening.
- **A webhook does not exist until the workflow is active.** An inactive
  workflow 404s the production path. That is the first thing to check on a
  reported 404.
- The instance's advertised URL matters. Behind a proxy, set `WEBHOOK_URL` (and
  `N8N_HOST`/`N8N_PROTOCOL`) or n8n hands out URLs that resolve internally only.
- **Auth is the workflow's job unless the edge enforces it.** Assume anything
  under `/webhook/*` is reachable by whoever can reach the host. If a webhook
  needs auth, enforce it inside the workflow (header auth on the Webhook node, a
  shared-secret check, or the customer's gateway policy). Confirm with the
  customer where the boundary actually is; do not assume their WAF or SSO covers
  the webhook paths, since path-level bypasses for webhooks are a common and
  deliberate configuration.
- Browser callers need the origin in `N8N_CORS_ALLOW_ORIGIN` plus a restart. A
  healthy preflight returns 204 with an `access-control-allow-origin` echo.
- When curl-testing through a CDN or WAF, send a `User-Agent`. A missing UA gets
  bot-flagged independently of any rule you configured.

---

## Triggering for a test

- The API and MCP can only fire **webhook-shaped** triggers (webhook, form,
  chat). Manual, Schedule, and polling triggers return "workflow cannot be
  triggered externally".
- To exercise a Schedule- or poll-triggered flow, add a **temporary Webhook
  trigger** plus a seed node that emits what the real trigger would, wired into
  the first real node. Harden that first node to accept either source:

  ```javascript
  let meta = {};
  try { meta = $('Real Trigger').item.json; } catch (e) { meta = $json || {}; }
  ```

  Activate, call it, inspect, then remove the temporary branch before handoff.
- **Reactivating a polling trigger resets its baseline.** Only items created
  after reactivation fire, so re-seed test data after every edit cycle.
- Workflows in the `waiting` state are invisible to the executions list. Read
  them by id, or from the instance logs.

---

## Encryption key: the failure that looks like everything else

Every stored credential and API key is encrypted with the instance's
`N8N_ENCRYPTION_KEY`. If that key changes, every credential fails to decrypt and
every API key returns `invalid signature` at once.

- Set it explicitly and pin it. If it is unset, n8n generates one and writes it
  into its data directory; a rebuild that loses that directory loses every
  credential.
- Never let a deploy script shell-evaluate the env file if it contains command
  substitution, and never template the key from a random generator that runs per
  deploy.
- **Changing the key is a credential-rotation event**, not a fix: existing
  credentials and API keys become unreadable and must be recreated. Schedule it
  as a maintenance window.
- Diagnostic: sudden `invalid signature` on a key that worked, plus
  "could not decrypt" on credentials, equals a key change. Do not chase the API.

---

## Field gotchas worth keeping loaded

- **Object literals inside `{{ }}` break the expression extender.**
  `={{ JSON.stringify({ ... }) }}` in an HTTP Request `jsonBody` fails
  non-deterministically with `ExpressionExtensionError: invalid syntax`. Build
  the body in a Code node and reference it bare: `jsonBody: "={{ $json.rpc }}"`.
  For flat bodies, use `specifyBody: "keypair"` with simple per-field
  expressions instead.
- **A `responseMode: responseNode` webhook needs
  `onError: "continueRegularOutput"`**, or validation rejects it ("webhooks
  should always send a response, even on error").
- **In a Code node, read upstream data by node name**, not `$json`, whenever
  another node sits between producer and consumer. An HTTP node's response
  replaces `$json` and quietly poisons downstream references.
- **Binary in a Code node is not base64.** With filesystem binary mode,
  `item.binary.data.data` is the literal marker `filesystem-v2`. Use
  `await this.helpers.getBinaryDataBuffer(0, 'data')`.
- **MCP tag operations take the tag NAME under the key `tag`.** `tagId` or
  `name` returns `success: true` and silently no-ops. Verify by re-listing.
- **The validator flags deliberate parallel branches** (a Respond node and a
  work branch off the same output) as an error-handler mistake. That is a false
  positive; a live execution is the arbiter, not the linter.

---

## The toolkit

Every engagement directory and every client care kit carries the same scripts in
`scripts/`. Node built-ins only, no packages. Use them rather than hand-rolling
API calls, and trust them over your own reasoning when the two disagree.

| Command | When |
|---|---|
| `./scripts/doctor.sh [env]` | Start of a session, or when something feels wrong. Checks env, reachability, API capability, repo state. |
| `./scripts/health-check.sh [hours] [--env <env>]` | Before diagnosing. Instance up, workflows active, recent failures, and which workflows are inactive. Exit 1 on a failure in the window. |
| `./scripts/drift-check.sh [env]` | Before trusting `workflows/`. Exit 1 on drift. |
| `./scripts/export-all.sh [env]` | Before every change. The rollback point. |
| `./scripts/validate.sh <file>` | Before every deploy. Offline, no instance needed. |

### Drift is the check people skip

`drift-check` compares the repository against what is actually deployed. It
ignores canvas positions, node ids, timestamps, pinned data, and sticky notes; it
reports parameters, connections, credentials, typeVersions, disabled nodes, and
active state. A node moved on the canvas is not drift. A changed parameter is.

Three outcomes and what each means:

- **ONLY ON INSTANCE** — a workflow was built in the UI and never exported. It
  has no rollback point. Export it before anything else happens to it.
- **CHANGED** — the canvas and the repo disagree. Someone edited live, or a
  change never reached the instance. Find out which before you touch it.
- **ONLY IN REPO** — deleted or renamed on the instance, or never deployed.

Resolving drift by blindly exporting is how a deliberate change gets erased, and
resolving it by blindly deploying is how a live fix gets reverted. Read the diff.

## Ops checklist

1. **Which environment?** Resolve from the engagement `.env`. Default dev. Prod
   only by name and only through the agreed promotion path.
2. **Read/trigger only?** MCP is fine.
3. **Editing node JSON?** UI Save, else API `PUT` with the field allowlist. DB
   write is last resort.
4. **Edited?** Confirm `versionId == activeVersionId`. An editor save needs
   Publish; an API `PUT` on an active workflow is live at once. On 1.x, or
   after a database write: deactivate, then activate.
5. **Verify at runtime.** Fresh execution shows the new behavior, or it did not
   ship.
6. **Webhook 404?** Workflow active? Production vs test path? Advertised
   `WEBHOOK_URL` correct?
7. **`invalid signature` / credentials broken?** Suspect the encryption key
   before anything else.
8. **Moving workflows between instances?** Remap credential ids, scan the JSON
   for embedded hostnames and values, then reactivate.
9. **Building, not operating?** Wrong skill.

---

## Authoring skills (not ops)

`using-n8n-mcp-skills` (router), `n8n-mcp-tools-expert`, `n8n-workflow-patterns`,
`n8n-node-configuration`, `n8n-expression-syntax`, `n8n-validation-expert`,
`n8n-code-javascript`, `n8n-code-python`, `n8n-code-tool`, `n8n-agents`,
`n8n-subworkflows`, `n8n-error-handling`, `n8n-binary-and-data`.
