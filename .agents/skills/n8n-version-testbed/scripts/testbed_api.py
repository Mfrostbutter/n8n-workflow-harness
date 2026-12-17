#!/usr/bin/env python3
"""Set up and load a throwaway n8n over its own API. Standard library only. Prints no secret.

  testbed_api.py bootstrap  --url U --state DIR
      wait for the REST API, create the owner, mint an API key into DIR/api.key
  testbed_api.py types      --url U --state DIR
      write the node and credential types the editor serves to DIR/types.json
  testbed_api.py credential --url U --state DIR --type T --name N --field key=ENVVAR [...]
      create a credential from environment variables, record its id in DIR/ledger.json
  testbed_api.py import     --url U --state DIR [--replace OLD=NEW] [--bind TYPE=NAME] [--activate] FILE [...]
      create or update each workflow (name, nodes, connections, settings), bind credentials by ledger name
"""
import argparse, json, os, secrets, sys, time, urllib.error, urllib.request

OWNER_EMAIL = "owner@testbed.test"


def http(method, url, body=None, headers=None):
    h = {"Content-Type": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), e.headers
    except (urllib.error.URLError, ConnectionError, OSError):
        return 0, "", {}


def as_json(text):
    try:
        return json.loads(text)
    except ValueError:
        return None


def ledger(state):
    path = os.path.join(state, "ledger.json")
    data = json.load(open(path)) if os.path.exists(path) else {}
    data.setdefault("credentials", {})
    data.setdefault("workflows", {})
    return path, data


def secret_file(path, make=None):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        if make is None:
            return None
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(make())
    return open(path).read().strip()


def bootstrap(a):
    # /healthz answers before the REST routes do, and the editor then serves HTML with 200. Wait for JSON.
    deadline, settings = time.time() + 240, None
    while time.time() < deadline:
        s, t, _ = http("GET", a.url + "/rest/settings")
        settings = as_json(t) if s == 200 else None
        if settings and "data" in settings:
            break
        time.sleep(2)
    else:
        sys.exit("the REST API did not come up in 240 s")

    pw = secret_file(os.path.join(a.state, "owner.pw"), lambda: "Aa1" + secrets.token_urlsafe(18))
    s, t, _ = http("POST", a.url + "/rest/owner/setup", {"email": OWNER_EMAIL, "firstName": "Test", "lastName": "Bed", "password": pw})
    if s == 200 and as_json(t) is None:
        sys.exit("owner setup answered 200 without JSON; the API is not ready")
    if s not in (200, 400):
        sys.exit(f"owner setup failed: HTTP {s}")
    print("owner:", "created" if s == 200 else "already set up", f"({OWNER_EMAIL}, password in owner.pw)")

    key_path = os.path.join(a.state, "api.key")
    if secret_file(key_path) is None:
        auth = session(a)
        s, t, _ = http("GET", a.url + "/rest/api-keys/scopes", headers=auth)
        scopes = (as_json(t) or {}).get("data") if s == 200 else None
        body = {"label": f"testbed-{int(time.time())}", "expiresAt": None}
        if scopes:
            body["scopes"] = scopes
        s, t, _ = http("POST", a.url + "/rest/api-keys", body, auth)
        key = ((as_json(t) or {}).get("data") or {}).get("rawApiKey")
        if s != 200 or not key:
            sys.exit(f"API key creation failed: HTTP {s}")
        secret_file(key_path, lambda: key)
        print(f"API key: created with {len(scopes or [])} scopes, in api.key")
    s, t, _ = http("GET", a.url + "/api/v1/workflows?limit=1", headers={"X-N8N-API-KEY": secret_file(key_path)})
    if s != 200:
        sys.exit(f"the API key does not work on the public API: HTTP {s}")
    print(f"ready at {a.url}")


def session(a):
    # The session cookie is Secure, so over http it is carried by hand.
    pw = secret_file(os.path.join(a.state, "owner.pw")) or sys.exit("no owner.pw; run bootstrap first")
    s, t, h = http("POST", a.url + "/rest/login", {"emailOrLdapLoginId": OWNER_EMAIL, "password": pw}, {"browser-id": "n8n-testbed"})
    cookie = next((c.split(";")[0] for c in (h.get_all("Set-Cookie") or []) if c.startswith("n8n-auth=")), "")
    if s != 200 or not cookie:
        sys.exit(f"login failed: HTTP {s}")
    return {"Cookie": cookie, "browser-id": "n8n-testbed"}


def types(a):
    # The editor's lists include what the packages do not: generated Tool and HITL variants, registry nodes.
    auth = session(a)
    s, t, _ = http("GET", a.url + "/types/nodes.json", headers=auth)
    nodes_raw = as_json(t) if s == 200 else None
    s2, t2, _ = http("GET", a.url + "/types/credentials.json", headers=auth)
    creds_raw = as_json(t2) if s2 == 200 else None
    if not isinstance(nodes_raw, list) or not isinstance(creds_raw, list):
        sys.exit(f"the editor type lists are not available: HTTP {s} and {s2}")
    nodes = {}
    for d in nodes_raw:
        v = d["version"] if isinstance(d["version"], list) else [d["version"]]
        nodes[d["name"]] = sorted(set(nodes.get(d["name"], [])) | set(v))
    out = os.path.join(a.state, "types.json")
    json.dump({"source": "editor", "nodes": nodes, "credentials": sorted(c["name"] for c in creds_raw)}, open(out, "w"))
    print(f"{len(nodes)} node types, {len(creds_raw)} credential types (editor lists) -> {out}")


def api(a, method, path, body=None):
    key = secret_file(os.path.join(a.state, "api.key"))
    s, t, _ = http(method, a.url + "/api/v1" + path, body, {"X-N8N-API-KEY": key})
    return s, as_json(t) or {"message": t[:300]}


def credential(a):
    path, led = ledger(a.state)
    data = {}
    for pair in a.field:
        k, env = pair.split("=", 1)
        if env not in os.environ:
            sys.exit(f"environment variable {env} is not set")
        data[k] = os.environ[env]
    s, r = api(a, "POST", "/credentials", {"name": a.name, "type": a.type, "data": data})
    if s not in (200, 201):
        sys.exit(f"credential not created: HTTP {s} {str(r.get('message'))[:300]}")
    led["credentials"][a.name] = {"id": r["id"], "type": a.type}
    json.dump(led, open(path, "w"), indent=2)
    print(f"credential {a.name} ({a.type}): created, id recorded in ledger.json")


def import_workflows(a):
    path, led = ledger(a.state)
    binds = dict(b.split("=", 1) for b in a.bind)
    failed = 0
    for f in a.files:
        text = open(f).read()
        for rep in a.replace:
            old, new = rep.split("=", 1)
            text = text.replace(old, new)
        wf = json.loads(text)
        for n in wf["nodes"]:
            for ctype, ref in (n.get("credentials") or {}).items():
                if ctype in binds:
                    entry = led["credentials"].get(binds[ctype]) or sys.exit(f"no credential named {binds[ctype]} in the ledger")
                    ref["id"], ref["name"] = entry["id"], binds[ctype]
        body = {k: wf.get(k, {}) for k in ("name", "nodes", "connections", "settings")}
        wid = led["workflows"].get(wf["name"])
        s, r = api(a, "PUT", f"/workflows/{wid}", body) if wid else api(a, "POST", "/workflows", body)
        if s not in (200, 201):
            failed += 1
            print(f"{os.path.basename(f)}: FAILED HTTP {s} {str(r.get('message'))[:300]}")
            continue
        led["workflows"][wf["name"]] = r["id"]
        json.dump(led, open(path, "w"), indent=2)
        line = f"{os.path.basename(f)}: {'updated' if wid else 'created'} {r['id']}, {len(r['nodes'])} nodes"
        if a.activate:
            s, act = api(a, "POST", f"/workflows/{r['id']}/activate")
            line += f", activate HTTP {s} active={act.get('active')}"
            if s != 200:
                failed += 1
                line += f" {str(act.get('message'))[:200]}"
        print(line)
    print("RESULT:", "ok" if not failed else f"{failed} failed")
    sys.exit(1 if failed else 0)


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = p.add_subparsers(dest="cmd", required=True)
for name in ("bootstrap", "types", "credential", "import"):
    s = sub.add_parser(name)
    s.add_argument("--url", required=True)
    s.add_argument("--state", required=True)
    if name == "credential":
        s.add_argument("--type", required=True)
        s.add_argument("--name", required=True)
        s.add_argument("--field", action="append", default=[], required=True)
    if name == "import":
        s.add_argument("--replace", action="append", default=[])
        s.add_argument("--bind", action="append", default=[])
        s.add_argument("--activate", action="store_true")
        s.add_argument("files", nargs="+")
args = p.parse_args()
args.url = args.url.rstrip("/")
{"bootstrap": bootstrap, "types": types, "credential": credential, "import": import_workflows}[args.cmd](args)
