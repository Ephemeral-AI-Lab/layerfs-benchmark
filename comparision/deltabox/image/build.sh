#!/bin/bash
# Build the layerfs-vs-deltabox image.
#
#   comparision/deltabox/image/build.sh <layerfs-checkout> <deltabox-lite-checkout>
#
# Assembles a build context from `git archive` of the two pinned commits and
# builds the image Dockerfile describes. Needs the local images
# layerfs-lab-dev:1.85.1 (the LayerFS lab's dev image: Rust 1.85.1, fuse3,
# git, python3) and layerfs-bench:v2 (../../../image/), and network for crates.
set -euo pipefail
LAYERFS=$1
DELTABOX=$2
LAYERFS_COMMIT=27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109
DELTABOX_COMMIT=2c8765964782b26385f8b19140e63240090fbad7
HERE=$(cd "$(dirname "$0")" && pwd)
CTX=$(mktemp -d)
trap 'rm -rf "$CTX"' EXIT
mkdir "$CTX/layerfs-src" "$CTX/deltabox-lite"
git -C "$LAYERFS" archive "$LAYERFS_COMMIT" | tar -x -C "$CTX/layerfs-src"
git -C "$DELTABOX" archive "$DELTABOX_COMMIT" | tar -x -C "$CTX/deltabox-lite"
cp "$HERE/Dockerfile" "$CTX/Dockerfile"
docker build -t "layerfs-vs-deltabox:${LAYERFS_COMMIT:0:7}-${DELTABOX_COMMIT:0:7}" "$CTX"
