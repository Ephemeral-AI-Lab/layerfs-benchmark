# concurrent-commits — 2026-12-03

**3 of 3 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `concurrent-commits`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.91 → 0.78 |
| Free disk | host 1009.4 GB → 1009.4 GB; Docker 940.0 GiB → 940.1 GiB |
| Wall time | 13.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-workspace-lifecycle/concurrent-commits/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| W3 | K=2 | — | — | 48.8 | — |
| W3 | K=4 | — | — | 101.3 | — |
| W3 | K=8 | — | — | 108.5 | — |

### Concurrent Commits

| K | One Commit alone | Fastest | Slowest | Slowest extra wait | Extra wait ÷ one Commit |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 60.8 | 39.5 | 48.8 | 0.0 | 0.00× |
| 4 | 37.3 | 62.6 | 101.3 | 64.0 | 1.72× |
| 8 | 38.5 | 36.3 | 108.5 | 70.0 | 1.82× |

## Observations

- K=2: alone 60.8 ms, fastest 39.5 ms, slowest 48.8 ms, extra wait 0.0 ms (0.00× of one Commit).
- K=4: alone 37.3 ms, fastest 62.6 ms, slowest 101.3 ms, extra wait 64.0 ms (1.72× of one Commit).
- K=8: alone 38.5 ms, fastest 36.3 ms, slowest 108.5 ms, extra wait 70.0 ms (1.82× of one Commit).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- Each K value runs on its own Store and Sandbox; K commit CLI calls are launched simultaneously behind a thread barrier.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.

## Cleanup

COMPLETE
