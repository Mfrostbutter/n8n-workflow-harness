#!/usr/bin/env bash
# A throwaway n8n of one exact version on Podman or Docker, bound to 127.0.0.1, to run workflows on that version.
#
#   testbed.sh up <version> [port] [--pull]   start it, create the owner account and an API key
#   testbed.sh types <version>                write the node and credential types the image ships
#   testbed.sh env <version>                  print the exports a test script needs (paths, never values)
#   testbed.sh status                         list the testbed containers
#   testbed.sh stop <version>                 stop one; nothing is removed
#
# State: ~/.n8n-testbed/<version>/ (mode 700) holds port, owner.pw, api.key, ledger.json, types.json.
# Env: N8N_TESTBED_STATE, N8N_TESTBED_IMAGE (full image reference), N8N_TESTBED_ENVFILE (extra container env),
#      CONTAINER_RUNTIME=podman|docker.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATE_ROOT="${N8N_TESTBED_STATE:-$HOME/.n8n-testbed}"
REGISTRIES=("docker.n8n.io/n8nio/n8n" "ghcr.io/n8n-io/n8n" "docker.io/n8nio/n8n")

RT="${CONTAINER_RUNTIME:-}"
if [ -z "$RT" ]; then
  for r in podman docker; do command -v "$r" >/dev/null 2>&1 && { RT="$r"; break; }; done
fi
[ -n "$RT" ] && command -v "$RT" >/dev/null 2>&1 || { echo "no container runtime found (podman or docker)" >&2; exit 2; }
"$RT" info >/dev/null 2>&1 || { echo "$RT is installed but not running" >&2; exit 2; }

cmd="${1:-}"; V="${2:-}"
name() { echo "n8n-tb-${V//./-}"; }
state() { echo "$STATE_ROOT/$V"; }
need_version() { [ -n "$V" ] || { echo "usage: testbed.sh $cmd <version>" >&2; exit 2; }; }
port_of() { cat "$(state)/port" 2>/dev/null || { echo "no testbed for $V; run: testbed.sh up $V" >&2; exit 2; }; }

free_port() {
  python3 - <<'EOF'
import socket
for p in range(5700, 5800):
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", p)); print(p); break
    except OSError:
        pass
    finally:
        s.close()
EOF
}

# The first image reference for this version that is already local; with --pull, the first that pulls.
resolve_image() {
  local pull="$1" ref
  if [ -n "${N8N_TESTBED_IMAGE:-}" ]; then REGISTRIES=("${N8N_TESTBED_IMAGE%:*}"); fi
  for r in "${REGISTRIES[@]}"; do
    ref="$r:$V"
    "$RT" image inspect "$ref" >/dev/null 2>&1 && { echo "$ref"; return 0; }
  done
  if [ "$pull" = yes ]; then
    for r in "${REGISTRIES[@]}"; do
      ref="$r:$V"
      echo "pulling $ref" >&2
      "$RT" pull "$ref" >&2 && { echo "$ref"; return 0; }
    done
  fi
  return 1
}

case "$cmd" in
  up)
    need_version
    port=""; pull=no
    for a in "${@:3}"; do [ "$a" = "--pull" ] && pull=yes || port="$a"; done
    d="$(state)"; mkdir -p "$d"; chmod 700 "$STATE_ROOT" "$d"
    if "$RT" container inspect "$(name)" >/dev/null 2>&1; then
      "$RT" start "$(name)" >/dev/null
      port="$(port_of)"
    else
      image="$(resolve_image "$pull")" || {
        echo "n8n $V is not a local image. Pulling is a download: get the user's OK, then run: testbed.sh up $V --pull" >&2
        exit 3
      }
      [ -n "$port" ] || port="$(free_port)"
      envfile=()
      [ -n "${N8N_TESTBED_ENVFILE:-}" ] && envfile=(--env-file "$N8N_TESTBED_ENVFILE")
      "$RT" run -d --name "$(name)" -p "127.0.0.1:$port:5678" \
        -e N8N_DIAGNOSTICS_ENABLED=false -e N8N_PERSONALIZATION_ENABLED=false -e N8N_VERSION_NOTIFICATIONS_ENABLED=false \
        -e GENERIC_TIMEZONE="${TZ_NAME:-Europe/Berlin}" -e TZ="${TZ_NAME:-Europe/Berlin}" \
        ${envfile[@]+"${envfile[@]}"} "$image" >/dev/null
      echo "$port" > "$d/port"
      echo "$image" > "$d/image"
    fi
    python3 "$HERE/testbed_api.py" bootstrap --url "http://127.0.0.1:$port" --state "$d"
    echo "n8n $("$RT" exec "$(name)" n8n --version 2>/dev/null | tail -1), container $(name), image $(cat "$d/image"), state $d"
    ;;
  types)
    need_version
    # The editor's lists are complete; the image packages alone miss generated Tool and HITL variants.
    if ! python3 "$HERE/testbed_api.py" types --url "http://127.0.0.1:$(port_of)" --state "$(state)"; then
      echo "falling back to the node packages in the image (no generated tool variants, no registry nodes)" >&2
      "$RT" cp "$HERE/dump_node_types.js" "$(name):/tmp/dump_node_types.js"
      "$RT" exec "$(name)" node /tmp/dump_node_types.js > "$(state)/types.json"
      python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(len(d['nodes']), 'node types,', len(d['credentials']), 'credential types (image packages) ->', sys.argv[1])" "$(state)/types.json"
    fi
    ;;
  env)
    need_version
    echo "export N8N_URL=http://127.0.0.1:$(port_of)"
    echo "export N8N_KEY_FILE=$(state)/api.key"
    echo "export N8N_TESTBED_STATE_DIR=$(state)"
    ;;
  status)
    "$RT" ps -a --filter "name=n8n-tb-" --format '{{.Names}}  {{.Status}}  {{.Ports}}  {{.Image}}'
    ;;
  stop)
    need_version
    "$RT" stop "$(name)" >/dev/null && echo "stopped $(name); state kept in $(state)"
    ;;
  *)
    sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'
    exit 2
    ;;
esac
