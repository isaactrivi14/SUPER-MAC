#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Blood gate for LUCIUS: pinned toolchain, generic CPU (no AVX2 assumption).
set -eu
cd "$(dirname "$0")"
export BLOOD_CPU=generic
expected="blood 0.0.28"
version="$(blood --version)"
printf '%s\n' "$version"
case "$version" in
    "$expected" | "$expected "*)
        ;;
    *)
        printf 'error: expected Blood 0.0.28, got: %s\n' "$version" >&2
        exit 1
        ;;
esac
blood check
blood test
blood lint
