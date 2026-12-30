#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Prints the image metadata as KEY=value lines for $GITHUB_OUTPUT: registry,
# image name, version, tags, and whether this run publishes the image.
#
# Tags (docs/ESTRUCTURA.md): main publishes `<fedora>-<date>-<commit>`, the
# Fedora release and `latest`. `tag` is pushed and signed first; `extra_tags`
# are only added once the signature has been verified, so `latest` never
# points to an unchecked image.
# An image is published only from a push or a manual run on main, and only
# when the signing key is configured (ADR-002, rule 7). Branches and pull
# requests build and test the image, but never publish it.
#
# Inputs (environment): IMAGE_NAME, GITHUB_REPOSITORY_OWNER, GITHUB_SHA,
# GITHUB_REF, GITHUB_REF_NAME, GITHUB_EVENT_NAME, HAS_SIGNING_KEY (true when both
# COSIGN_PRIVATE_KEY and COSIGN_PASSWORD are set).
set -euo pipefail

: "${IMAGE_NAME:?}" "${GITHUB_REPOSITORY_OWNER:?}" "${GITHUB_SHA:?}"
: "${GITHUB_REF:?}" "${GITHUB_REF_NAME:?}" "${GITHUB_EVENT_NAME:?}"

containerfile="${CONTAINERFILE:-image/Containerfile}"
registry="ghcr.io/${GITHUB_REPOSITORY_OWNER,,}"
fedora="$(sed -nE 's#^FROM ghcr\.io/ublue-os/[^:]+:([0-9]+)@sha256:.*#\1#p' "$containerfile" | head -n 1)"
if [[ -z "$fedora" ]]; then
    echo "ERROR: no pinned ghcr.io/ublue-os base image in $containerfile" >&2
    exit 1
fi
version="${fedora}-$(date -u +%Y%m%d)-${GITHUB_SHA:0:7}"

if [[ "$GITHUB_REF" == "refs/heads/main" ]]; then
    tag="${version}"
    extra_tags="${fedora} latest"
else
    slug="$(printf '%s' "$GITHUB_REF_NAME" | tr '[:upper:]' '[:lower:]' \
        | sed -E 's/[^a-z0-9._-]+/-/g; s/^[-.]+//; s/-+$//' | cut -c 1-100)"
    tag="br-${slug}"
    extra_tags=""
fi

publish=false
if [[ "$GITHUB_EVENT_NAME" != "push" && "$GITHUB_EVENT_NAME" != "workflow_dispatch" ]]; then
    reason="Este evento (${GITHUB_EVENT_NAME}) no publica imágenes."
elif [[ "$GITHUB_REF" != "refs/heads/main" ]]; then
    reason="Solo main publica imágenes: esta rama (${GITHUB_REF_NAME}) se construye y se prueba, pero no se publica."
elif [[ "${HAS_SIGNING_KEY:-false}" != "true" ]]; then
    reason="Faltan los secretos COSIGN_PRIVATE_KEY y COSIGN_PASSWORD: la imagen se construye y se prueba, pero no se publica (docs/guias/clave-de-firma.md)."
elif [[ ! -s cosign.pub ]]; then
    reason="Falta cosign.pub en el repositorio: la imagen se construye y se prueba, pero no se publica."
else
    publish=true
    reason="Se publica y se firma."
fi

cat <<EOF
registry=${registry}
image=${registry}/${IMAGE_NAME}
fedora=${fedora}
version=${version}
tag=${tag}
extra_tags=${extra_tags}
tags=${tag}${extra_tags:+ ${extra_tags}}
publish=${publish}
reason=${reason}
EOF
