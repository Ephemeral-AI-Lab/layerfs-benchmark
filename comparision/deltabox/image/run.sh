#!/bin/bash
# Run one deltabox comparison suite in a fresh container of the layerfs-vs-deltabox image.
#
#   comparision/deltabox/image/run.sh <repo-folder> <storage|speed> <out-folder> [--cases T1,T3]
#
# <repo-folder> is a plain copy of this repository (an export, not a mount:
# a Docker bind of a LayerFS host mount keeps it busy). The container is
# privileged (FUSE for both tools, Landlock and seccomp for deltabox-lite),
# its /work is an anonymous ext4 volume removed with the container, and the
# suite runs as the ordinary user `bench` (LayerFS host mode refuses root).
# Results land in <out-folder>/<suite>.json.
set -euo pipefail
REPO=$(cd "$1" && pwd)
SUITE=$2
OUT=$3
shift 3
IMAGE=${BENCH_IMAGE:-layerfs-vs-deltabox:27dcb85-2c87659}
IMAGE_ID=$(docker image inspect -f '{{.Id}}' "$IMAGE")
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
docker run --rm --privileged --label layerfs-vs-deltabox=1 \
  -e BENCH_IMAGE="$IMAGE $IMAGE_ID" \
  -e LAYERFS_SOURCE=27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109 \
  -e DELTABOX_SOURCE=2c8765964782b26385f8b19140e63240090fbad7 \
  -v /work -v "$REPO":/repo:ro -v "$OUT":/out \
  "$IMAGE" bash -c '
    set -u
    chown bench:bench /work
    setpriv --reuid=1000 --regid=1000 --init-groups env HOME=/home/bench \
      python3 -B /repo/comparision/deltabox/'"$SUITE"'/src/run.py --work /work --out /work/out "$@"
    rc=$?
    cp -r /work/out/. /out/
    exit $rc' _ "$@"
