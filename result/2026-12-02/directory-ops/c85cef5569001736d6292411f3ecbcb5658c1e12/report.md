# directory-ops — 2026-12-02

**3 of 3 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `directory-ops`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 1.35 → 1.48 |
| Free disk | host 1013.0 GB → 1012.9 GB; Docker 943.4 GiB → 943.4 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-workspace-one-shot/directory-ops/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| N1 | 10k files | 33.8 | 10.5 | 9.6 | 6.7 |
| N2 | 10k files | 34.1 | 2364.9 | 492.5 | 6.6 |
| N3 | 50 levels | 39.1 | 26.6 | 14.2 | 5.0 |

## Observations

- N1 (`mv tree tree2`, 10k files): Exec 10.5 ms, Commit 9.6 ms, Unmount 6.7 ms.
- N2 (`rm -rf tree`, 10k files): Exec 2364.9 ms, Commit 492.5 ms, Unmount 6.6 ms.
- N3 (50-level `mkdir -p` + 4 KiB leaf): Exec 26.6 ms, Commit 14.2 ms, Unmount 5.0 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 with native Docker (`linux/amd64` `layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- One sample per row on independent Stores; no plain-directory reference rows per #219.

## Cleanup

COMPLETE
