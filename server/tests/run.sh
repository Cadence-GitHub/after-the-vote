#!/usr/bin/env bash
# Run the smoke test against an already-built local image on its own network.
set -euo pipefail
umask 077
if [ "$(id -u)" -eq 0 ]; then
    echo "Run this test as an unprivileged Docker user." >&2
    exit 1
fi
cd "$(dirname "$0")/.."
image=${1:-after-the-vote:site}
scratch=$(mktemp -d)
network="after-the-vote-test-${scratch##*.}"
container="$network"
network_id=""
container_id=""
cleanup() {
    status=$?
    trap - EXIT
    if [ -n "$container_id" ]; then
        docker logs "$container_id" >&2 || true
        docker rm -f "$container_id" >/dev/null || status=1
    fi
    if [ -n "$network_id" ]; then docker network rm "$network_id" >/dev/null || status=1; fi
    rm -f "$scratch/client.json" "$scratch/data/keys.json" || status=1
    rmdir "$scratch/data" "$scratch" || status=1
    exit "$status"
}
trap cleanup EXIT
mkdir "$scratch/data"
python3 - "$scratch" <<'PY'
import hashlib
import json
import secrets
import sys
from pathlib import Path

directory = Path(sys.argv[1])
keys = [secrets.token_urlsafe(32) for _ in range(2)]
(directory / "client.json").write_text(json.dumps(keys))
(directory / "data" / "keys.json").write_text(json.dumps({
    f"test-{i}": hashlib.sha256(key.encode()).hexdigest()
    for i, key in enumerate(keys)
}))
PY
network_id=$(docker network create --internal --opt com.docker.network.bridge.gateway_mode_ipv4=isolated "$network")
container_id=$(docker create --name "$container" --network "$network_id" --network-alias after-the-vote \
    --user "$(id -u):$(id -g)" --read-only --cap-drop ALL --security-opt no-new-privileges \
    --memory 256m --pids-limit 64 --cpus 1 \
    --mount "type=bind,source=$scratch/data,target=/data,readonly" \
    -e MCP_ALLOWED_HOSTS=after-the-vote:8000 "$image")
docker start "$container_id" >/dev/null
docker inspect "$container_id" --format 'User={{.Config.User}} ReadOnly={{.HostConfig.ReadonlyRootfs}} CapDrop={{.HostConfig.CapDrop}} SecurityOpt={{.HostConfig.SecurityOpt}} {{range .Mounts}}Mount={{.Destination}} RW={{.RW}} {{end}}Bindings={{json .HostConfig.PortBindings}}'
docker network inspect "$network_id" --format 'Internal={{.Internal}} IPv6={{.EnableIPv6}} Options={{json .Options}}'
docker exec "$container_id" python -c 'import os, pathlib; assert os.getuid() != 0; assert not pathlib.Path("/var/run/docker.sock").exists(); assert not any(line.split()[1] == "00000000" for line in pathlib.Path("/proc/net/route").read_text().splitlines()[1:]); print("PASS unprivileged, no Docker socket or IPv4 default route")'
docker run --rm -i --network "$network_id" --read-only --cap-drop ALL --security-opt no-new-privileges \
    --memory 256m --pids-limit 64 --entrypoint python "$image" \
    -c "$(cat tests/smoke.py)" < "$scratch/client.json"
# Revoke both disposable keys, restart, then exercise the same endpoint again.
printf '{}\n' > "$scratch/data/keys.json"
docker restart "$container_id" >/dev/null
docker run --rm -i --network "$network_id" --read-only --cap-drop ALL --security-opt no-new-privileges \
    --entrypoint python "$image" -c '
import json, sys, time
import httpx2
key = json.load(sys.stdin)[0]
for attempt in range(30):
    try:
        response = httpx2.post("http://after-the-vote:8000/mcp", headers={"Authorization": "Bearer " + key}, timeout=2, trust_env=False)
        assert response.status_code == 401
        break
    except httpx2.TransportError:
        time.sleep(1)
else:
    raise RuntimeError("Server did not restart")
for path in ("/", "/static/site.css"):
    assert httpx2.get("http://after-the-vote:8000" + path, timeout=2, trust_env=False).status_code == 200
print("PASS keys revoked after restart; website still public")
' < "$scratch/client.json"
docker stop "$container_id" >/dev/null
# Check missing and malformed configuration without any network.
for bad in missing malformed; do
    if [ "$bad" = missing ]; then
        rm "$scratch/data/keys.json"
    else
        printf 'invalid\n' > "$scratch/data/keys.json"
    fi
    if output=$(docker run --rm --network none --user "$(id -u):$(id -g)" \
        --read-only --cap-drop ALL --security-opt no-new-privileges \
        --mount "type=bind,source=$scratch/data,target=/data,readonly" \
        --entrypoint python "$image" -c 'import app' 2>&1); then
        echo "FAIL: $bad configuration accepted"
        exit 1
    fi
    [[ "$output" == *"Missing or invalid /data/keys.json"* ]]
    echo "PASS $bad key file fails closed"
done
echo 'RESULT: PASS' 
