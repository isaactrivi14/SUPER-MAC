#!/bin/bash
# The steps of the image that do not need Uriel, each with the time that it takes.
set -euo pipefail
export IMAGE_NAME=lucius IMAGE_REGISTRY=ghcr.io/example IMAGE_VERSION=sonda IMAGE_REVISION=sonda
for step in 22 25 30 50 55 56 70; do
    file=$(ls /ctx/image/build/$step-*.sh); start=$SECONDS
    echo "==> ${file##*/}"; bash "$file"; echo "    ($(( SECONDS - start )) s)"
done
ls -la /usr/lib/modules/*/initramfs.img /usr/share/plymouth/themes/lucius | head -20
ls /usr/share/locale/es/LC_MESSAGES | grep -i setup
ls -la /usr/share/wallpapers | grep -E 'Default|Fedora|Lucius|F45'
