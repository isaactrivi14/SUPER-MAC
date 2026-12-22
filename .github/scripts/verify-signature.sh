#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Checks a published, signed LUCIUS image the way people and installed systems
# will (ADR-002, rule 6):
#
#   1. `cosign verify` accepts it with the repository's cosign.pub;
#   2. the signature is in the `.sig` tag that containers/image reads;
#   3. skopeo accepts it with the trust policy shipped inside the image, as bootc
#      does on an installed system;
#   4. the same policy with another key rejects it.
#
# Runs as the CI user, from the repository root, after `podman login` (root) and
# `docker login` (CI user). Needs cosign, skopeo, podman, python3 and sudo.
# Usage: verify-signature.sh LOCAL_IMAGE IMAGE@DIGEST
set -euo pipefail

local_image="${1:?usage: verify-signature.sh LOCAL_IMAGE IMAGE@DIGEST}"
remote="${2:?usage: verify-signature.sh LOCAL_IMAGE IMAGE@DIGEST}"
work="$(mktemp -d)"
trap 'sudo rm -rf "$work"' EXIT

# Writes a copy of the image's policy.json whose LUCIUS entries use another key file.
policy_with_key() {
    python3 - "$work/policy.json" "$1" "$2" <<'EOF'
import json
import sys

source, key, target = sys.argv[1:4]
with open(source, encoding="utf-8") as f:
    policy = json.load(f)
changed = 0
for requirements in policy.get("transports", {}).get("docker", {}).values():
    for requirement in requirements:
        if requirement.get("keyPath") == "/etc/pki/containers/lucius.pub":
            requirement["keyPath"] = key
            changed += 1
if not changed:
    sys.exit("ERROR: policy.json has no LUCIUS entries")
with open(target, "w", encoding="utf-8") as f:
    json.dump(policy, f, indent=4)
EOF
}

# Copies the published image into local storage under the given policy file.
copy_with_policy() {
    sudo skopeo copy --quiet --policy "$1" --registries.d "$work/registries.d" \
        "docker://$remote" "containers-storage:localhost/lucius-$2:ci"
}

echo "1. cosign verify con cosign.pub"
cosign verify --key cosign.pub "$remote" > "$work/verify.json"
echo "   ok"

echo "2. La firma está en la etiqueta .sig"
sig_ref="$(cosign triangulate "$remote")"
sudo skopeo inspect --raw "docker://$sig_ref" > /dev/null
echo "   ok: $sig_ref"

echo "3. La política de la propia imagen acepta la imagen"
cid="$(sudo podman create "$local_image")"
sudo podman cp "$cid:/etc/containers/policy.json" "$work/policy.json"
sudo podman cp "$cid:/etc/containers/registries.d" "$work/registries.d"
sudo podman cp "$cid:/etc/pki/containers/lucius.pub" "$work/lucius.pub"
sudo podman rm "$cid" > /dev/null
sudo chown -R "$(id -u):$(id -g)" "$work"
if ! cmp -s "$work/lucius.pub" cosign.pub; then
    echo "ERROR: the key inside the image is not cosign.pub" >&2
    exit 1
fi
policy_with_key "$work/lucius.pub" "$work/policy-own.json"
copy_with_policy "$work/policy-own.json" verified
echo "   ok"

echo "4. Con otra clave, la misma política la rechaza"
COSIGN_PASSWORD="" cosign generate-key-pair --output-key-prefix "$work/other" > /dev/null 2>&1
policy_with_key "$work/other.pub" "$work/policy-other.json"
if copy_with_policy "$work/policy-other.json" rejected 2> "$work/rejected.log"; then
    echo "ERROR: the policy accepted a signature made with another key" >&2
    exit 1
fi
if ! grep -qi "rejected\|signature" "$work/rejected.log"; then
    echo "ERROR: skopeo failed for a reason other than the signature:" >&2
    cat "$work/rejected.log" >&2
    exit 1
fi
echo "   ok: $(head -n 1 "$work/rejected.log")"
