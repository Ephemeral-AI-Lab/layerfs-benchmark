# layerfs-vs-deltabox: one image for every arm of comparision/deltabox.
# Build context:
#   deltabox-lite/  exported from lab/deltabox-lite (git 2c8765964782, v0.5.0)
#   layerfs-src/    `git archive 27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109` of LayerFS
# LayerFS host mode needs the host CLI (default feature `machine`); the sealed
# Linux bundle carries only the guest worker build of `layerfs`, so the CLI and
# its daemon are built here, together, from the same source.

FROM rust:1.89-bookworm AS deltabox
WORKDIR /src
COPY deltabox-lite/ /src/
ENV CARGO_BUILD_JOBS=3
RUN cargo build --release --locked -p deltabox \
 && install -m 0755 target/release/deltabox /usr/local/bin/deltabox

# The repository's pinned toolchain (1.85.1) as the lab builds it.
FROM layerfs-lab-dev:1.85.1 AS layerfs
WORKDIR /src
COPY layerfs-src/ /src/
ENV CARGO_HOME=/cargo TMPDIR=/tmp CARGO_INCREMENTAL=0 \
    LAYERFS_BUILD_COMMIT=27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109 LAYERFS_BUILD_DIRTY=false
RUN cargo build --locked --release -j 3 -p layerfs-cli --bin layerfs \
 && cargo build --locked --release -j 3 -p layerfs-daemon --bin layerfs-daemon \
 && install -m 0755 target/release/layerfs target/release/layerfs-daemon /usr/local/bin/

FROM layerfs-bench:v2 AS benchdata

# The lab dev image (Debian 12 bookworm) already carries fuse3, git, python3
# 3.11 and openssl; reusing it avoids a package download at build time.
FROM layerfs-lab-dev:1.85.1
COPY --from=deltabox /usr/local/bin/deltabox /opt/deltabox/bin/deltabox
COPY --from=layerfs /usr/local/bin/layerfs /usr/local/bin/layerfs-daemon /opt/layerfs/bin/
COPY --from=benchdata /opt/layerfs-bench/data/s1/node_modules /opt/data/s1/node_modules
COPY --from=benchdata /opt/layerfs-bench/data/click /opt/data/click
ENV PATH=/opt/layerfs/bin:/opt/deltabox/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
RUN git config --system user.email bench@localhost \
 && git config --system user.name bench \
 && git config --system init.defaultBranch main
# Every arm runs as this ordinary user: LayerFS host mode refuses root, and
# deltabox-lite gets the same user for a level comparison.
RUN useradd -m -u 1000 -s /bin/bash bench
