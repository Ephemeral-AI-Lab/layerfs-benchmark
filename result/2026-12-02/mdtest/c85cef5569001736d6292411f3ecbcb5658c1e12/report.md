# mdtest — 2026-12-02

**2 of 2 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `mdtest`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 0.71 → 0.65 |
| Free disk | host 1010.5 GB → 1010.5 GB; Docker 941.1 GiB → 941.1 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-basic/mdtest/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| M01 | 512 files | 26.7 | 1829.8 | 9.1 | 3.6 |
| M02 | 512 dirs | 24.8 | 1902.0 | 13.6 | 12.6 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| M01 | File creation ops/s | 4490.0 ops/s |
| M01 | File stat ops/s | 1245640.2 ops/s |
| M01 | File removal ops/s | 7717.8 ops/s |
| M02 | Directory creation ops/s | 4010.0 ops/s |
| M02 | Directory stat ops/s | 1012009.3 ops/s |
| M02 | Directory removal ops/s | 5016.7 ops/s |

## Observations

- M01 (512 files): Exec 1829.8 ms, Commit 9.1 ms; File creation ops/s: 4490.0 ops/s, File stat ops/s: 1245640.2 ops/s, File removal ops/s: 7717.8 ops/s.
- M02 (512 dirs): Exec 1902.0 ms, Commit 13.6 ms; Directory creation ops/s: 4010.0 ops/s, Directory stat ops/s: 1012009.3 ops/s, Directory removal ops/s: 5016.7 ops/s.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 with native Docker (`linux/amd64` `layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- `OMPI_ALLOW_RUN_AS_ROOT=1` set for OpenMPI single-rank execution inside the Sandbox container.

## Cleanup

COMPLETE
