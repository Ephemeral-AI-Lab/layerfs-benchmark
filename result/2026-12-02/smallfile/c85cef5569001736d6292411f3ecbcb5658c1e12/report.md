# smallfile — 2026-12-02

**5 of 5 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `smallfile`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 0.62 → 0.71 |
| Free disk | host 1010.5 GB → 1010.5 GB; Docker 941.1 GiB → 941.1 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-basic/smallfile/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| L01 | create | 27.5 | 3668.3 | 48.2 | 5.7 |
| L02 | read | 24.3 | 3642.2 | 7.1 | 5.0 |
| L03 | stat | 25.2 | 3642.8 | 10.7 | 5.9 |
| L04 | rename | 27.2 | 3690.7 | 26.8 | 4.2 |
| L05 | delete | 27.6 | 3685.9 | 24.1 | 4.5 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| L01 | smallfile files/s | 6785.1 files/s |
| L02 | smallfile files/s | 8739.7 files/s |
| L03 | smallfile files/s | 26840.2 files/s |
| L04 | smallfile files/s | 5054.5 files/s |
| L05 | smallfile files/s | 6277.9 files/s |

## Observations

- L01 (create): Exec 3668.3 ms, Commit 48.2 ms, 6785.1 files/s.
- L02 (read): Exec 3642.2 ms, Commit 7.1 ms, 8739.7 files/s.
- L03 (stat): Exec 3642.8 ms, Commit 10.7 ms, 26840.2 files/s.
- L04 (rename): Exec 3690.7 ms, Commit 26.8 ms, 5054.5 files/s.
- L05 (delete): Exec 3685.9 ms, Commit 24.1 ms, 6277.9 files/s.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 with native Docker (`linux/amd64` `layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- L02–L05 starting state generated once with the exact L01 `smallfile` create parameters and imported into each row's own fresh Store.

## Cleanup

COMPLETE
