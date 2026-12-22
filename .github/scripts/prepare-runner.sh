#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Prepares a GitHub-hosted Ubuntu runner to build and boot system images:
# frees disk space, moves root's container storage and temporary files to the
# larger /mnt disk when there is one, makes Podman save layers fast, and installs
# QEMU, the OVMF firmware and cwebp, for the pictures of the boot test.
set -euo pipefail

echo "::group::Disco antes de limpiar"
df -h / /mnt 2>/dev/null || df -h /
echo "::endgroup::"

# Large preinstalled toolchains that these workflows never use.
sudo rm -rf /usr/share/dotnet /usr/local/lib/android /opt/ghc /usr/local/.ghcup \
    /opt/hostedtoolcache/CodeQL /usr/local/share/boost /usr/share/swift
sudo docker image prune --all --force > /dev/null 2>&1 || true

# Container images and VM disks take 30-40 GB: keep them on whichever disk has
# more free space. Runners usually have a second disk on /mnt, whose size varies.
avail_gb() { df --output=avail -BG "$1" | tail -n 1 | tr -dc '0-9'; }
root_gb="$(avail_gb /)"
mnt_gb=0
if mountpoint -q /mnt; then
    mnt_gb="$(avail_gb /mnt)"
fi
if (( mnt_gb > root_gb )); then
    for dir in /var/lib/containers /var/tmp; do
        sudo mkdir -p "/mnt$dir" "$dir"
        sudo mount --bind "/mnt$dir" "$dir"
    done
    sudo chmod 1777 /var/tmp
    sudo mkdir -p /mnt/work
    sudo chown "$(id -u):$(id -g)" /mnt/work
    echo "WORK_DIR=/mnt/work" >> "${GITHUB_ENV:-/dev/null}"
    echo "Contenedores y discos de VM en /mnt: ${mnt_gb} GB libres (/ tiene ${root_gb} GB)"
else
    echo "WORK_DIR=${RUNNER_TEMP:-/tmp}" >> "${GITHUB_ENV:-/dev/null}"
    echo "Contenedores y discos de VM en /: ${root_gb} GB libres (/mnt tiene ${mnt_gb} GB)"
fi

# With the kernel's default for redirect_dir, Podman cannot take the upper folder of the
# overlay as the new layer: it compares the whole system twice, file by file, which took
# five minutes for each layer of the image, however small. Without it, a layer is what changed.
# The runner comes with an empty storage and a database that names no driver, and Podman takes
# no other configuration until they are gone.
echo "::group::Almacén de Podman"
sudo cat /etc/containers/storage.conf 2> /dev/null || echo "Sin /etc/containers/storage.conf"
sudo podman system reset --force
sudo install -d -m 0755 /etc/containers
sudo tee /etc/containers/storage.conf > /dev/null <<'EOF'
# Installed by .github/scripts/prepare-runner.sh.
[storage]
driver = "overlay"
graphroot = "/var/lib/containers/storage"
runroot = "/run/containers/storage"

[storage.options.overlay]
mountopt = "nodev,metacopy=off,redirect_dir=off"
EOF
sudo podman info | grep -iE 'overlay|metacopy'
echo "::endgroup::"

echo "::group::Instalar QEMU, OVMF y cwebp"
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq qemu-system-x86 qemu-utils ovmf webp > /dev/null
echo "::endgroup::"

if [[ -e /dev/kvm ]]; then
    echo "KVM: disponible"
else
    echo "::warning title=Sin KVM::La máquina virtual irá sin aceleración y mucho más lenta."
fi

echo "::group::Disco y herramientas después de preparar"
df -h / /mnt 2>/dev/null || df -h /
free -m
nproc
podman --version
skopeo --version
qemu-system-x86_64 --version | head -1
echo "::endgroup::"
