#!/usr/bin/env python3
"""Check workflow JSON files against the node types one n8n version ships. Standard library only, offline.

  check_workflows.py --types <types.json> [--v3] <workflow.json | dir> [...]

types.json comes from `testbed.sh types <version>`. Errors: a node type, typeVersion or credential type
the version does not ship. With --v3, also the workflow-level changes of n8n 3 that a type list cannot
show (see RULES): the image still lists old versions of some nodes that v3 no longer runs. Prints names and types only, never parameter values. Ends with RESULT: ok or the counts;
exit 1 on an error.

RULES (--v3), mirrored from n8n's own breaking-change rules, packages/cli/src/modules/breaking-changes/rules/v3:
  get-paired-item       error    $getPairedItem in a node's parameters (removed)
  evaluate-expression   error    $evaluateExpression in Code node JavaScript (removed)
  subworkflow-source    error    Execute Sub-workflow source "localFile" or "url" (removed)
  always-output-data    warning  "Always Output Data" on a node with more than one main output (behaviour changes)
  agent-version         warning  AI Agent below 2 runs with version 2 behaviour; removed modes fail
  edit-image-version    error    Edit Image below 2 (removed)
  gmail-trigger         warning  Gmail Trigger below 1.4 runs with 1.4 behaviour
  chat-trigger-embedded warning  embedded chat receives JSON WebSocket frames
  slack-trigger         warning  the Slack API credential needs a signature secret, or activation fails
  community-node        warning  unverified community packages are off by default
"""
import glob, json, os, sys

MULTI_OUTPUT = (".if", ".switch", ".compareDatasets", ".splitInBatches", ".textClassifier")
NATIVE = ("n8n-nodes-base.", "@n8n/n8n-nodes-langchain.")


def main_outputs(wf, node):
    wired = len((wf.get("connections", {}).get(node["name"], {}) or {}).get("main", []))
    declared = 2 if node["type"].endswith(MULTI_OUTPUT) or node.get("onError") == "continueErrorOutput" else 1
    return max(wired, declared)


def v3_findings(wf, node, known):
    t, params = node["type"], node.get("parameters") or {}
    text = json.dumps(params)
    if "$getPairedItem" in text:
        yield "error", "get-paired-item", "uses $getPairedItem; use $('Node').item, .pairedItem(n) or .itemMatching(n)"
    if t == "n8n-nodes-base.code" and "$evaluateExpression" in str(params.get("jsCode", "")):
        yield "error", "evaluate-expression", "calls $evaluateExpression(), removed from the Code node"
    if t == "n8n-nodes-base.executeWorkflow" and params.get("source") in ("localFile", "url"):
        yield "error", "subworkflow-source", f"source '{params['source']}' is removed; use the database or parameter source"
    if node.get("alwaysOutputData") is True and main_outputs(wf, node) > 1:
        yield "warning", "always-output-data", "Always Output Data on a multi-output node: the empty item is added only when every output is empty. Check by run"
    if t.endswith("langchain.agent") and node.get("typeVersion", 0) < 2:
        yield "warning", "agent-version", "AI Agent below 2 runs with version 2 behaviour; the removed modes fail. Replace with the latest AI Agent"
    if t == "n8n-nodes-base.editImage" and node.get("typeVersion", 0) < 2:
        yield "error", "edit-image-version", "Edit Image below 2 is removed; replace with version 2"
    if t == "n8n-nodes-base.gmailTrigger" and node.get("typeVersion", 0) < 1.4:
        yield "warning", "gmail-trigger", "runs with version 1.4 behaviour"
    if t.endswith("langchain.chatTrigger") and params.get("mode") == "webhook":
        yield "warning", "chat-trigger-embedded", "embedded chat now receives JSON WebSocket frames"
    if t == "n8n-nodes-base.slackTrigger":
        yield "warning", "slack-trigger", "the Slack API credential needs a signature secret"
    if not t.startswith(NATIVE) and not known:
        yield "warning", "community-node", "community node; unverified packages are off by default"


def files_of(args):
    for a in args:
        if os.path.isdir(a):
            yield from sorted(f for f in glob.glob(os.path.join(a, "**", "*.json"), recursive=True)
                              if not f.endswith(".zones.json"))
        else:
            yield a


argv = sys.argv[1:]
if "--types" not in argv:
    sys.exit(__doc__)
types = json.load(open(argv[argv.index("--types") + 1]))
v3 = "--v3" in argv
paths = [a for i, a in enumerate(argv) if a not in ("--types", "--v3") and (i == 0 or argv[i - 1] != "--types")]
errors = warnings = checked = 0
for path in files_of(paths):
    try:
        wf = json.load(open(path))
    except ValueError:
        continue
    if not isinstance(wf, dict) or not isinstance(wf.get("nodes"), list):
        continue
    checked += 1
    found = []
    for n in wf["nodes"]:
        have = types["nodes"].get(n["type"])
        if n["type"].startswith(NATIVE) and have is None:
            found.append(("error", "node-type", n["name"], f"{n['type']} is not in this version"))
        elif have is not None and n.get("typeVersion") not in have:
            found.append(("error", "type-version", n["name"], f"{n['type']} v{n.get('typeVersion')} is not in this version (has {', '.join(map(str, have))})"))
        for ctype in n.get("credentials") or {}:
            if ctype not in types["credentials"]:
                found.append(("error", "credential-type", n["name"], f"credential type {ctype} is not in this version"))
        if v3:
            found += [(lvl, rule, n["name"], msg) for lvl, rule, msg in v3_findings(wf, n, have is not None)]
    errors += sum(f[0] == "error" for f in found)
    warnings += sum(f[0] == "warning" for f in found)
    print(f"{path}: {len(wf['nodes'])} nodes, {'no findings' if not found else str(len(found)) + ' finding(s)'}")
    for lvl, rule, node, msg in found:
        print(f"  {lvl:7} {rule:21} {node}: {msg}")
if not checked:
    sys.exit("no workflow JSON found")
print(f"RESULT: {'ok' if not errors and not warnings else f'{errors} error(s), {warnings} warning(s)'} ({checked} file(s))")
sys.exit(1 if errors else 0)
