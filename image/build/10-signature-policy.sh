#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Trust policy for LUCIUS images (ADR-002). An installed system only accepts
# LUCIUS images signed with the LUCIUS key: the public key goes to
# /etc/pki/containers/lucius.pub, policy.json requires a sigstore signature for
# every LUCIUS variant, and registries.d tells containers/image where the
# signatures are.
#
# LUCIUS_ROOT and LUCIUS_CTX are only set by the tests (tests/image/).
set -euo pipefail

: "${IMAGE_REGISTRY:?}"
root="${LUCIUS_ROOT:-}"
ctx="${LUCIUS_CTX:-/ctx}"

key_src="$ctx/cosign.pub"
key_path=/etc/pki/containers/lucius.pub
# Every variant is listed, so that `bootc switch` between variants is verified too.
variants=(lucius lucius-nvidia lucius-nvidia-legacy)

if [[ ! -s "$key_src" ]]; then
    echo "WARNING: cosign.pub is missing: this image will not require signed updates." >&2
    echo "         The CI does not publish images built without it (ADR-002, rule 7)." >&2
    exit 0
fi

install -D -m 0644 "$key_src" "$root$key_path"

repos=()
for variant in "${variants[@]}"; do
    repos+=("${IMAGE_REGISTRY}/${variant}")
done

python3 - "$root/etc/containers/policy.json" "$key_path" "${repos[@]}" <<'EOF'
import json
import sys

path, key, repos = sys.argv[1], sys.argv[2], sys.argv[3:]
with open(path, encoding="utf-8") as f:
    policy = json.load(f)
docker = policy.setdefault("transports", {}).setdefault("docker", {})
for repo in repos:
    docker[repo] = [{
        "type": "sigstoreSigned",
        "keyPath": key,
        "signedIdentity": {"type": "matchRepository"},
    }]
with open(path, "w", encoding="utf-8") as f:
    json.dump(policy, f, indent=4)
    f.write("\n")
print(f"policy.json: {len(repos)} LUCIUS repositories require signatures")
EOF

install -d "$root/etc/containers/registries.d"
{
    echo "# LUCIUS: read sigstore signatures from the registry (ADR-002)."
    echo "docker:"
    for repo in "${repos[@]}"; do
        echo "  ${repo}:"
        echo "    use-sigstore-attachments: true"
    done
} > "$root/etc/containers/registries.d/lucius.yaml"
