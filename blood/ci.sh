#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Blood gate for LUCIUS: pinned toolchain, generic CPU (no AVX2 assumption).
set -eu
cd "$(dirname "$0")"
export BLOOD_CPU=generic
blood --version
blood check
blood test
blood lint
