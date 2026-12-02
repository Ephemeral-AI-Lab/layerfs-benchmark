# concurrent-commits — 2026-12-02

**3 of 3 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `concurrent-commits`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 1.05 → 1.04 |
| Free disk | host 1012.1 GB → 1012.1 GB; Docker 942.6 GiB → 942.6 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-workspace-lifecycle/concurrent-commits/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| W3 | K=2 | — | — | 14.5 | — |
| W3 | K=4 | — | — | 24.7 | — |
| W3 | K=8 | — | — | 38.3 | — |

### Concurrent Commits

| K | One Commit alone | Fastest | Slowest | Slowest extra wait | Extra wait ÷ one Commit |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 7.9 | 11.4 | 14.5 | 6.6 | 0.83× |
| 4 | 10.2 | 16.7 | 24.7 | 14.5 | 1.42× |
| 8 | 11.9 | 21.8 | 38.3 | 26.4 | 2.21× |

## Observations

- K=2: alone 7.9 ms, fastest 11.4 ms, slowest 14.5 ms, extra wait 6.6 ms (0.83× of one Commit).
- K=4: alone 10.2 ms, fastest 16.7 ms, slowest 24.7 ms, extra wait 14.5 ms (1.42× of one Commit).
- K=8: alone 11.9 ms, fastest 21.8 ms, slowest 38.3 ms, extra wait 26.4 ms (2.21× of one Commit).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 with native Docker (`linux/amd64` `layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- Each K value runs on its own Store and Sandbox; K commit CLI calls are launched simultaneously behind a thread barrier.

## Cleanup

COMPLETE
