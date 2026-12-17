#!/usr/bin/env python3
"""Re-run the gotchas that can be checked without a human, a model or a licence, on one n8n instance.

  recheck.py --url http://127.0.0.1:5700 --key-file ~/.n8n-testbed/3.4.1/api.key [--exec "podman exec n8n-tb-3-4-1"]

Meant for a throwaway instance (n8n-version-testbed): it creates workflows named "gotcha-recheck: ..."
and one data table, and leaves them deactivated. Prints one line per check: the id, what was seen, and
HOLDS (the gotcha still applies), GONE (it no longer applies) or UNKNOWN. Standard library only.
"""
import argparse, json, shlex, subprocess, sys, time, urllib.error, urllib.request

p = argparse.ArgumentParser()
p.add_argument("--url", required=True)
p.add_argument("--key-file", required=True)
p.add_argument("--exec", default="", help="container exec prefix, for the checks that run inside the container")
a = p.parse_args()
URL, KEY, STAMP = a.url.rstrip("/"), open(a.key_file).read().strip(), str(int(time.time()))


def http(method, url, body=None, key=True):
    h = {"Content-Type": "application/json"}
    if key:
        h["X-N8N-API-KEY"] = KEY
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read().decode()
            return r.status, (json.loads(t) if t[:1] in "{[" else {"text": t[:200]})
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        return e.code, (json.loads(t) if t[:1] in "{[" else {"message": t[:200]})


def api(method, path, body=None):
    return http(method, URL + "/api/v1" + path, body)


def node(name, ntype, version, params, x, **extra):
    return dict({"name": name, "type": ntype, "typeVersion": version, "position": [x, 0], "parameters": params}, **extra)


def link(*names):
    return {s: {"main": [[{"node": t, "type": "main", "index": 0}]]} for s, t in zip(names, names[1:])}


def hook(path):
    return node("Hook", "n8n-nodes-base.webhook", 2.1, {"path": path, "responseMode": "onReceived", "options": {}}, 0, webhookId=path)


def create(label, nodes, connections):
    s, r = api("POST", "/workflows", {"name": f"gotcha-recheck: {label} {STAMP}", "nodes": nodes, "connections": connections, "settings": {}})
    if s not in (200, 201):
        raise RuntimeError(f"create {label}: HTTP {s} {str(r.get('message'))[:160]}")
    return r["id"]


def run(label, nodes, connections):
    """Create, activate, fire the webhook, wait, return (status, runData), deactivate."""
    wid = create(label, nodes, connections)
    s, r = api("POST", f"/workflows/{wid}/activate")
    if s != 200:
        raise RuntimeError(f"activate {label}: HTTP {s} {str(r.get('message'))[:160]}")
    path = next(n["parameters"]["path"] for n in nodes if n["type"].endswith(".webhook"))
    for _ in range(30):  # the webhook can lag the activate call
        if http("GET", f"{URL}/webhook/{path}", key=False)[0] == 200:
            break
        time.sleep(0.5)
    ex = None
    for _ in range(40):
        time.sleep(0.5)
        s, r = api("GET", f"/executions?workflowId={wid}&limit=1")
        ex = (r.get("data") or [None])[0]
        if ex and ex.get("status") not in ("running", "new", "waiting", None):
            break
    api("POST", f"/workflows/{wid}/deactivate")
    if not ex:
        raise RuntimeError(f"{label}: no execution")
    s, full = api("GET", f"/executions/{ex['id']}?includeData=true")
    return ex["status"], full["data"]["resultData"].get("runData", {})


def outputs(rundata, name):
    runs = rundata.get(name) or []
    return [len(o or []) for o in (runs[0].get("data", {}).get("main", []) if runs else [])]


def first_json(rundata, name):
    main = rundata[name][0]["data"]["main"]
    return main[0][0]["json"] if main and main[0] else {}


def report(cid, seen, verdict):
    print(f"{cid:28} {verdict:8} {seen}")


def guarded(cid, fn):
    try:
        fn()
    except Exception as e:  # one failing check must not hide the others
        report(cid, f"check did not run: {str(e)[:170]}", "UNKNOWN")


def set_fields(name, expr, x):
    return node(name, "n8n-nodes-base.set", 3.4, {"assignments": {"assignments": [{"id": "1", "name": "v", "type": "string", "value": expr}]}, "options": {}}, x)


def raw(name, obj, x, **extra):
    return node(name, "n8n-nodes-base.set", 3.4, {"mode": "raw", "jsonOutput": json.dumps(obj), "options": {}}, x, **extra)


def split(name, field, x):
    return node(name, "n8n-nodes-base.splitOut", 1, {"fieldToSplitOut": field, "options": {}}, x)


def check_expressions():
    cases = [("object literal", "={{ ({a: 1, b: 2}).a }}", "1"), ("|| {}", "={{ ($json.missing || {}).x ?? 'fallback' }}", "fallback"),
             (".find() || {}", "={{ ([{k: 1}, {k: 2}].find(x => x.k === 3) || {}).k ?? 'none' }}", "none"),
             ("arrow IIFE", "={{ (s => ({ v: s * 2 }))(21).v }}", "42"), ("bare undefined", "={{ undefined ?? 'u' }}", "u")]
    seen, bad = [], 0
    for i, (label, expr, want) in enumerate(cases):
        status, rd = run(f"expr {i}", [hook(f"gr-expr-{i}-{STAMP}"), set_fields("Set", expr, 208)], link("Hook", "Set"))
        got = str(first_json(rd, "Set").get("v")) if status == "success" and "Set" in rd else f"<{status}>"
        bad += got != want
        seen.append(f"{label}: {got}")
    report("expr-object-literal", "; ".join(seen), "HOLDS" if bad else "GONE")


def check_seed_multiplies():
    def build(once):
        extra = {"executeOnce": True} if once else {}
        nodes = [hook(f"gr-seed-{int(once)}-{STAMP}"), raw("First", {"rows": [1, 2, 3]}, 208), split("Rows", "rows", 416),
                 raw("Second", {"list": [10, 20]}, 624, **extra), split("List", "list", 832)]
        return run(f"seed once={once}", nodes, link("Hook", "First", "Rows", "Second", "List"))[1]
    plain, once = outputs(build(False), "List"), outputs(build(True), "List")
    report("seed-set-multiplies", f"2-row list after 3 items: {plain[0]} items; with Execute Once: {once[0]}", "HOLDS" if plain[0] == 6 and once[0] == 2 else "GONE")


def check_compare_datasets():
    nodes = [hook(f"gr-cmp-{STAMP}"), raw("A", {"a": [{"invoice_id": "INV-1", "amount": 10}]}, 208), split("ItemsA", "a", 416),
             raw("B", {"b": [{"invoice_ref": "INV-1", "amount": 10}]}, 208), split("ItemsB", "b", 416),
             node("Compare", "n8n-nodes-base.compareDatasets", 2.3, {"mergeByFields": {"values": [{"field1": "invoice_id", "field2": "invoice_ref"}]}, "options": {}}, 624)]
    nodes[3]["position"], nodes[4]["position"] = [208, 208], [416, 208]
    conns = {"Hook": {"main": [[{"node": "A", "type": "main", "index": 0}, {"node": "B", "type": "main", "index": 0}]]},
             "A": {"main": [[{"node": "ItemsA", "type": "main", "index": 0}]]}, "B": {"main": [[{"node": "ItemsB", "type": "main", "index": 0}]]},
             "ItemsA": {"main": [[{"node": "Compare", "type": "main", "index": 0}]]}, "ItemsB": {"main": [[{"node": "Compare", "type": "main", "index": 1}]]}}
    status, rd = run("compare", nodes, conns)
    out = outputs(rd, "Compare")
    report("compare-different-keys", f"{status}; outputs [A only, same, different, B only] = {out}", "HOLDS" if out[1:3] == [0, 1] else "GONE" if out[1:3] == [1, 0] else "UNKNOWN")


def check_subworkflow_activate():
    wid = create("subworkflow", [node("Start", "n8n-nodes-base.executeWorkflowTrigger", 1.1, {"inputSource": "passthrough"}, 0), raw("Out", {"ok": True}, 208)], link("Start", "Out"))
    s1, r1 = api("POST", f"/workflows/{wid}/activate")
    api("POST", f"/workflows/{wid}/deactivate")
    s2, r2 = api("POST", f"/workflows/{wid}/publish")
    api("POST", f"/workflows/{wid}/deactivate")
    report("subworkflow-activate", f"/activate HTTP {s1} active={r1.get('active')}; /publish HTTP {s2}", "HOLDS" if s1 != 200 else "GONE")


def check_missing_credential():
    nodes = [hook(f"gr-cred-{STAMP}"), node("Call", "n8n-nodes-base.httpRequest", 4.3, {"url": "https://example.invalid", "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth", "options": {}}, 208)]
    wid = create("missing credential", nodes, link("Hook", "Call"))
    s, r = api("POST", f"/workflows/{wid}/activate")
    api("POST", f"/workflows/{wid}/deactivate")
    report("publish-missing-credential", f"activate HTTP {s} {str(r.get('message') or '')[:110]}", "GONE" if s != 200 else "HOLDS")


def check_api_shapes():
    wid = create("put", [hook(f"gr-put-{STAMP}"), raw("Out", {"ok": True}, 208)], link("Hook", "Out"))
    s, got = api("GET", f"/workflows/{wid}")
    s_all, r_all = api("PUT", f"/workflows/{wid}", got)
    s_ok, _ = api("PUT", f"/workflows/{wid}", {k: got[k] for k in ("name", "nodes", "connections", "settings")})
    report("put-rejects-get-body", f"PUT of the GET body: HTTP {s_all} {str(r_all.get('message') or '')[:70]}; four keys only: HTTP {s_ok}", "HOLDS" if s_all == 400 and s_ok == 200 else "GONE")

    body = {"name": f"gotcha-recheck: twin {STAMP}", "nodes": [raw("Out", {"ok": True}, 0)], "connections": {}, "settings": {}}
    (_, one), (_, two) = api("POST", "/workflows", body), api("POST", "/workflows", body)
    report("post-no-upsert", f"same name posted twice: {'two ids' if one.get('id') != two.get('id') else 'one id'}", "HOLDS" if one.get("id") != two.get("id") else "GONE")

    bad = node("Call", "n8n-nodes-base.httpRequest", 4.3, {"url": "https://example.invalid", "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth", "options": {}}, 0,
               credentials={"httpHeaderAuth": {"id": "doesNotExist0001", "name": "nobody"}})
    s, r = api("POST", "/workflows", {"name": f"gotcha-recheck: unknown credential {STAMP}", "nodes": [bad], "connections": {}, "settings": {}})
    report("create-unknown-credential", f"HTTP {s} {str(r.get('message') or '')[:90]}", "HOLDS" if s == 400 else "GONE")

    s, _ = http("GET", URL + "/api/v1/openapi.yml", key=False)
    report("openapi-without-auth", f"GET /api/v1/openapi.yml without a key: HTTP {s}", "HOLDS" if s == 200 else "GONE")


def check_data_table():
    s, t = api("POST", "/data-tables", {"name": f"gotcha_recheck_{STAMP}", "columns": [{"name": "k", "type": "string"}]})
    if s not in (200, 201):
        raise RuntimeError(f"data table: HTTP {s} {str(t.get('message'))[:120]}")
    s, r = api("DELETE", f"/data-tables/{t['id']}/rows")
    report("datatable-rows-delete", f"DELETE .../rows: HTTP {s} {str(r.get('message') or '')[:60]}", "HOLDS" if s == 405 else "GONE")
    if not a.exec:
        return report("cli-data-table", "skipped: no --exec prefix", "UNKNOWN")
    read = node("Rows", "n8n-nodes-base.dataTable", 1, {"resource": "row", "operation": "get", "dataTableId": {"__rl": True, "mode": "id", "value": t["id"]}, "returnAll": True}, 208, alwaysOutputData=True)
    wid = create("cli data table", [node("Start", "n8n-nodes-base.manualTrigger", 1, {}, 0), read], link("Start", "Rows"))
    out = subprocess.run(shlex.split(a.exec) + ["env", "N8N_RUNNERS_BROKER_PORT=5690", "n8n", "execute", f"--id={wid}"], capture_output=True, text=True, timeout=180)
    text = (out.stdout + out.stderr).strip().replace("\n", " ")
    disabled = "module is disabled" in text
    report("cli-data-table", f"n8n execute exit {out.returncode}: {text[-150:]}", "HOLDS" if disabled else "GONE" if out.returncode == 0 else "UNKNOWN")


def served(path, tries=20):
    """GET a production webhook until it is registered; return (status, v)."""
    for _ in range(tries):
        s, r = http("GET", f"{URL}/webhook/{path}", key=False)
        if s != 404:
            return s, r.get("v") if isinstance(r, dict) else None
        time.sleep(0.5)
    return 404, None


def value_flow(label, path, v):
    h = node("Hook", "n8n-nodes-base.webhook", 2.1, {"path": path, "responseMode": "lastNode", "options": {}}, 0, webhookId=f"{path}-{v}")
    nodes = [h, set_fields("Out", v, 208)]
    return create(label, nodes, link("Hook", "Out")), nodes


def check_publish_model():
    path = f"gr-put-{STAMP}"
    wid, nodes = value_flow("put on active", path, "A")
    api("POST", f"/workflows/{wid}/activate")
    before = served(path)[1]
    s, w = api("GET", f"/workflows/{wid}")
    api("PUT", f"/workflows/{wid}", {"name": w["name"], "nodes": [nodes[0], set_fields("Out", "B", 208)], "connections": link("Hook", "Out"), "settings": {}})
    time.sleep(1)
    after = served(path)[1]
    s, w = api("GET", f"/workflows/{wid}")
    new = f"gr-moved-{STAMP}"
    moved = dict(nodes[0], parameters=dict(nodes[0]["parameters"], path=new))
    api("PUT", f"/workflows/{wid}", {"name": w["name"], "nodes": [moved, set_fields("Out", "B", 208)], "connections": link("Hook", "Out"), "settings": {}})
    time.sleep(1)
    old_s, new_s = http("GET", f"{URL}/webhook/{path}", key=False)[0], http("GET", f"{URL}/webhook/{new}", key=False)[0]
    api("POST", f"/workflows/{wid}/deactivate")
    report("put-on-active", f"served {before} then {after} after PUT; versionId==activeVersionId {w.get('versionId') == w.get('activeVersionId')}", "GONE" if after == "B" else "HOLDS")
    report("path-edit-by-put", f"after a PUT with a new path: old HTTP {old_s}, new HTTP {new_s}", "GONE" if (old_s, new_s) == (404, 200) else "HOLDS")


def check_path_collision():
    seen = []
    for gap in (1, 0):
        path = f"gr-dup-{STAMP}-{gap}"
        ids = [value_flow(f"dup {gap} {v}", path, v)[0] for v in ("a", "b")]
        s1, _ = api("POST", f"/workflows/{ids[0]}/activate")
        time.sleep(gap)
        s2, _ = api("POST", f"/workflows/{ids[1]}/activate")
        time.sleep(2)
        active = api("GET", f"/workflows/{ids[1]}")[1].get("active")
        who = served(path, tries=4)[1]
        for w in ids:
            api("POST", f"/workflows/{w}/deactivate")
        seen.append((gap, s2, active, who))
    (_, paused, _, _), (_, s2, active, who) = seen
    report("path-collision-409", f"second activation after a 1 s pause: HTTP {paused}", "HOLDS" if paused == 409 else "GONE")
    report("path-collision-race", f"second activation with no pause: HTTP {s2}, active={active}, path answered by '{who}'", "HOLDS" if s2 == 200 and active and who == "a" else "GONE" if s2 == 409 else "UNKNOWN")


for cid, fn in (("put-on-active", check_publish_model), ("path-collision", check_path_collision), ("expr-object-literal", check_expressions), ("seed-set-multiplies", check_seed_multiplies), ("compare-different-keys", check_compare_datasets),
                ("subworkflow-activate", check_subworkflow_activate), ("publish-missing-credential", check_missing_credential),
                ("api-shapes", check_api_shapes), ("data-table", check_data_table)):
    guarded(cid, fn)
