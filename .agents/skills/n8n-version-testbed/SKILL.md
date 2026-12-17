---
name: n8n-version-testbed
description: >-
  Stand up a throwaway n8n of one exact version in a local container, load
  workflows into it over the API, run them against a labelled test set, and
  record what passed on which version. Use whenever the question is "does this
  run on version X": a customer's instance is on a different n8n version than
  the one a workflow was built on, an upgrade is planned and the workflows need
  a run on the target first, a workflow fails on the customer's version and
  passes on ours, a new n8n major or pre-release (n8n 3.x) needs trying, a
  hand-off file has to be proven importable on a version, or the user says test
  on 2.44, try it on 3.4.1, which version does this break on, node types per
  version, or throwaway instance. Also use for the static check of workflow
  JSON against the node types a version ships, and the n8n 2 to 3 workflow
  check. Not for a long-lived local n8n (scripts/n8n-local.sh), not for a
  production install (n8n-self-hosting), not for operating a live instance
  (n8n-instance-ops).
---

# n8n version testbed

A workflow that passes on one n8n version proves nothing about another. The
only proof is a run on that exact version. This skill makes that run cheap: one
container per version, side by side, each with its own owner, API key and
state directory, and the same test set against all of them.

Scripts are in `scripts/` of this skill. They need Podman or Docker, Python 3
and nothing else.

## 1. Name the versions

Take the exact version strings, not "2.44" or "latest": the customer's
instance version (`/rest/settings` or their `INSTANCE.md`), the version the
build ran on, and the upgrade target if there is one. A behaviour change can
sit between two patch releases of one minor.

## 2. Start one testbed per version

```bash
scripts/testbed.sh up 2.44.2          # uses a local image; never pulls on its own
scripts/testbed.sh up 3.4.1 --pull    # only after the user agreed to the download
scripts/testbed.sh status
```

`up` binds the container to 127.0.0.1 on the first free port from 5700,
waits for the REST API, creates the owner, and mints an API key with every
scope the version offers. State lands in `~/.n8n-testbed/<version>/`:
`port`, `image`, `owner.pw` and `api.key` (mode 600), `ledger.json`.
Running `up` again on an existing testbed starts it and changes nothing.

A pull is a download. Without `--pull` the script stops with exit 3 and says
so; ask first. It tries `docker.n8n.io`, then `ghcr.io/n8n-io/n8n`, then
Docker Hub, because the first one rate-limits unauthenticated pulls.

## 3. Check the files before importing them

```bash
scripts/testbed.sh types 3.4.1
scripts/check_workflows.py --types ~/.n8n-testbed/3.4.1/types.json --v3 path/to/workflows/
```

`types` reads the node and credential types the running editor serves, so the
check is against what that version offers, not against documentation. That
list includes the generated Tool and human-review variants of nodes and the
registry nodes, which the node packages in the image do not. The check
prints node names and types only, never parameter values, so it is safe to run
on files that must not be imported (step 4). `--v3` adds the workflow-level
changes of n8n 3 that a type list cannot show; the rules mirror n8n's own.
`assets/fixture-v2-leftovers.json` trips every rule and is the self-test.

On an instance of n8n 2.39 or later, Settings has a Migration Report that runs
n8n's full rule set, including the instance-level rules this check does not
have. Use it when there is an instance to look at; use this check on files.

## 4. Load only what may be loaded

A testbed is a test environment. A customer's exported workflows do not go
into it: they carry credential references, internal hostnames and often prompt
text with real examples. Load the synthetic variant of the build (invented
examples, placeholder ids, a stand-in address), and prove the customer-bound
files with the static check in step 3 plus a structural comparison with the
variant that ran.

```bash
eval "$(scripts/testbed.sh env 3.4.1)"        # N8N_URL, N8N_KEY_FILE, N8N_TESTBED_STATE_DIR

# a credential from environment variables; the value is never printed
MODEL_KEY=... python3 scripts/testbed_api.py credential --url "$N8N_URL" --state "$N8N_TESTBED_STATE_DIR" \
  --type openRouterApi --name "Testbed model" --field apiKey=MODEL_KEY

python3 scripts/testbed_api.py import --url "$N8N_URL" --state "$N8N_TESTBED_STATE_DIR" \
  --replace "http://stand-in.internal:8080=http://host.containers.internal:18441" \
  --bind openRouterApi="Testbed model" --activate workflows/*.json
```

Get the secret into the variable from your secret manager (for Infisical,
`infisical run --env dev -- ...`), never by printing it. `--replace` is a plain text replacement on the file, for a stand-in
address. From inside the container the host is `host.containers.internal` on
Podman and `host.docker.internal` on Docker. `import` keeps `name`, `nodes`,
`connections` and `settings`, updates on a second run (by name, through the
ledger), and ends with `RESULT: ok` or the number that failed.

Data tables, sub-workflow ids and anything else the build needs are the
build's own setup script; give it `N8N_URL` and `N8N_KEY_FILE` from `env`.

## 5. Run the labelled set, on every version

Run the same labelled test set against each testbed and compare outcomes, not
status codes. `references/labelled-run.md` has the contract: a stand-in that
knows the expected final state of every case, one receipt line per run with
cases, wrong and written twice. A run that ends `success` with a wrong case is
a failure; an execution that ends `error` on one version and `success` on
another is the finding.

Run more than once when a model is in the path. One reply that does not fit
the schema is model variance; the same case failing on one version only is a
version effect. Say which it was.

## 6. Record it

Per version: the exact version, the date, the image reference, the variant
that ran, cases and outcome counts, and what was not covered. Write it where
the files live (the engagement's results doc, the kit's README), so "passed on
3.4.1 on 2026-11-29" always sits next to what exactly passed.

## 7. Stop, do not remove

```bash
scripts/testbed.sh stop 3.4.1
```

The script has no remove command. A stopped testbed keeps its workflows,
executions and key for the rerun; removal is a separate decision and the
harness delete gate asks for it.

## What a testbed does not prove

- Queue mode, workers, Postgres: it is one process on SQLite.
- The customer's credentials, network and data: only their first run does.
- Node types of the customer-bound files that the synthetic variant swaps
  (their model provider, their SaaS node): list them as never run.
- Anything about an instance-level setting or licence feature.

## Reference

- `references/version-notes.md`: what differed between 2.44.2, 2.48.6 and
  3.4.1 when this was built, and the traps in standing an instance up.
- `references/labelled-run.md`: the labelled test set and receipt contract.
- `n8n-upgrade-plan`: the plan around an upgrade; this skill is its dev run.
- `n8n-gotchas`: version-boundary behaviour once it is confirmed here.
