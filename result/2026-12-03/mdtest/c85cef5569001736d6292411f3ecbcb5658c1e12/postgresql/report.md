# mdtest — 2026-12-03

**2 of 2 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `mdtest`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.39 → 0.60 |
| Free disk | host 1009.4 GB → 1009.4 GB; Docker 940.1 GiB → 940.1 GiB |
| Wall time | 5.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-basic/mdtest/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| M01 | 512 files | 100.0 | 1549.1 | 36.7 | 6.1 |
| M02 | 512 dirs | 121.7 | 1444.9 | 30.8 | 5.6 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| M01 | File creation ops/s | 5290.0 ops/s |
| M01 | File stat ops/s | 1418417.2 ops/s |
| M01 | File removal ops/s | 7309.9 ops/s |
| M02 | Directory creation ops/s | 6487.4 ops/s |
| M02 | Directory stat ops/s | 1329711.2 ops/s |
| M02 | Directory removal ops/s | 8464.2 ops/s |

## Observations

- M01 (512 files): Exec 1549.1 ms, Commit 36.7 ms; File creation ops/s: 5290.0 ops/s, File stat ops/s: 1418417.2 ops/s, File removal ops/s: 7309.9 ops/s.
- M02 (512 dirs): Exec 1444.9 ms, Commit 30.8 ms; Directory creation ops/s: 6487.4 ops/s, Directory stat ops/s: 1329711.2 ops/s, Directory removal ops/s: 8464.2 ops/s.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- `OMPI_ALLOW_RUN_AS_ROOT=1` set for OpenMPI single-rank execution inside the Sandbox container.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.

## Cleanup

COMPLETE
