# The one image of the LayerFS 2.0 benchmark campaign (#29): the root of every
# Sandbox in batches 1-4. Everything is fetched at a pinned commit while it
# builds, so build it straight from this repository's remote:
#
#   docker buildx build --platform linux/arm64 --load -t layerfs-bench:v2 \
#     "https://github.com/Ephemeral-AI-Lab/layerfs-benchmark.git#<commit>:image"
#
# Then record `docker image inspect --format '{{.Id}}' layerfs-bench:v2` and
# load it once: `layerfs machine load-image docker layerfs-bench:v2`.

FROM debian:bookworm-slim@sha256:e67eeead736ff7bbe258ef088bff683635c561b1fcfefad0806c1df4ab49ce0e

ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      build-essential autoconf automake libtool pkg-config git ca-certificates \
      python3 python3-yaml python3-pytest perl openssl procps sqlite3 zip \
      openmpi-bin libopenmpi-dev nodejs npm \
 && rm -rf /var/lib/apt/lists/*

ENV BENCH=/opt/layerfs-bench
WORKDIR /src

# Each tool: one commit fetched from GitHub, built unmodified.
RUN set -eux; \
    fetch() { git init -q "$2"; git -C "$2" fetch -q --depth 1 "https://github.com/$1.git" "$3"; git -C "$2" checkout -q FETCH_HEAD; }; \
    mkdir -p "$BENCH/bin" "$BENCH/agent"; \
    fetch axboe/fio fio ff930c4653ae3952d6b09ab3ec89671aeabf2cbe; \
    (cd fio && ./configure && make -j"$(nproc)"); \
    install -m 755 fio/fio "$BENCH/bin/fio"; \
    fetch billziss-gh/secfs.test secfs edf5eb4a108bfb41073f765aef0cdd32bb3ee1ed; \
    make -C secfs/fstools/src/fsx; \
    make -C secfs/fsstress; \
    install -m 755 secfs/fstools/src/fsx/fsx "$BENCH/bin/fsx"; \
    install -m 755 secfs/fsstress/fsstress "$BENCH/bin/fsstress"; \
    fetch hpc/ior ior 8e109900e24d45f1cd1184f108458f5fa9b4692c; \
    (cd ior && ./bootstrap && ./configure --without-mpiio CC=mpicc && make -j"$(nproc)"); \
    install -m 755 ior/src/mdtest "$BENCH/bin/mdtest"; \
    fetch pjd/pjdfstest pjdfstest 85a8aea9e685999ef0540392fd80535f873d7ff7; \
    (cd pjdfstest && autoreconf -ifs && ./configure && make pjdfstest); \
    mkdir -p "$BENCH/pjdfstest"; \
    cp -a pjdfstest/pjdfstest pjdfstest/tests "$BENCH/pjdfstest/"; \
    fetch distributed-system-analysis/smallfile "$BENCH/smallfile" aa2519de5bf0b3b383db2c31eacbf8ac4328e19c; \
    rm -rf "$BENCH/smallfile/.git"; \
    fetch pallets/click "$BENCH/agent/click" 934813e4d421071a1b3db3973c02fe2721359a6e; \
    cd / && rm -rf /src

# S1's dependency tree (batch 4): installed from the committed lockfile.
COPY s1/package.json s1/package-lock.json $BENCH/data/s1/
RUN cd "$BENCH/data/s1" \
 && npm ci --ignore-scripts --no-audit --no-fund \
 && npm cache clean --force

# What the run records next to the image digest.
RUN cd "$BENCH" \
 && sha256sum bin/* pjdfstest/pjdfstest > SHA256SUMS \
 && dpkg-query -W > PACKAGES \
 && du -sb data/s1/node_modules > S1_BYTES

WORKDIR /
