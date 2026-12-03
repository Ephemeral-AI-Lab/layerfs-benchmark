# repeat-cycles — 2026-12-03

**2 of 2 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `repeat-cycles`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.99 → 0.91 |
| Free disk | host 1009.3 GB → 1009.4 GB; Docker 940.0 GiB → 940.0 GiB |
| Wall time | 8.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-workspace-lifecycle/repeat-cycles/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| W1 | 20 cycles, total | 297.0 | 165.7 | 354.6 | 127.8 |
| W2 | 20 cycles, total | 117.3 | 162.8 | 342.2 | 5.9 |

Each time above is the sum over all cycles, not one call; the Cycles tables give each call.

### Cycles

#### W1

| Cycle | Mount | Exec | Commit | Unmount |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 111.0 | 15.5 | 30.8 | 5.3 |
| 2 | 12.1 | 7.2 | 19.0 | 7.7 |
| 3 | 9.0 | 7.2 | 18.5 | 6.5 |
| 4 | 11.5 | 10.0 | 18.8 | 5.7 |
| 5 | 12.2 | 7.3 | 17.6 | 8.0 |
| 6 | 9.5 | 8.4 | 19.3 | 6.2 |
| 7 | 9.4 | 7.5 | 17.1 | 7.8 |
| 8 | 9.2 | 6.7 | 15.2 | 5.0 |
| 9 | 10.4 | 8.4 | 18.8 | 8.3 |
| 10 | 11.2 | 8.1 | 14.2 | 4.7 |
| 11 | 10.2 | 7.2 | 14.6 | 6.0 |
| 12 | 9.0 | 7.5 | 14.9 | 6.4 |
| 13 | 7.4 | 8.8 | 15.5 | 5.3 |
| 14 | 8.3 | 7.3 | 15.4 | 5.1 |
| 15 | 10.1 | 7.7 | 15.8 | 7.7 |
| 16 | 7.5 | 8.3 | 20.8 | 6.5 |
| 17 | 10.1 | 6.6 | 14.0 | 5.8 |
| 18 | 8.2 | 7.0 | 16.5 | 5.8 |
| 19 | 9.2 | 8.3 | 17.9 | 7.6 |
| 20 | 11.5 | 10.6 | 19.9 | 6.2 |

Cycle 20 against cycle 2: Mount: 11.5 ms vs 12.1 ms; Exec: 10.6 ms vs 7.2 ms; Commit: 19.9 ms vs 19.0 ms; Unmount: 6.2 ms vs 7.7 ms.

#### W2

| Cycle | Mount | Exec | Commit | Unmount |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 117.3 | 13.2 | 25.3 | — |
| 2 | — | 6.6 | 16.9 | — |
| 3 | — | 6.5 | 16.4 | — |
| 4 | — | 8.8 | 16.2 | — |
| 5 | — | 7.4 | 15.1 | — |
| 6 | — | 10.0 | 20.1 | — |
| 7 | — | 9.0 | 30.5 | — |
| 8 | — | 10.6 | 19.8 | — |
| 9 | — | 13.0 | 18.8 | — |
| 10 | — | 7.1 | 19.9 | — |
| 11 | — | 10.3 | 18.9 | — |
| 12 | — | 6.7 | 13.7 | — |
| 13 | — | 7.8 | 15.8 | — |
| 14 | — | 6.0 | 14.8 | — |
| 15 | — | 8.4 | 14.6 | — |
| 16 | — | 6.3 | 13.3 | — |
| 17 | — | 6.3 | 13.1 | — |
| 18 | — | 6.1 | 13.5 | — |
| 19 | — | 6.2 | 12.4 | — |
| 20 | — | 6.4 | 13.0 | 5.9 |

Cycle 20 against cycle 2: Exec: 6.4 ms vs 6.6 ms; Commit: 13.0 ms vs 16.9 ms; Unmount: 5.9 ms vs — ms.

## Observations

- W1 cycle 20 vs cycle 2: Exec 10.6 vs 7.2 ms, Commit 19.9 vs 19.0 ms, Mount 11.5 vs 12.1 ms, Unmount 6.2 vs 7.7 ms.
- W2 cycle 20 vs cycle 2: Exec 6.4 vs 6.6 ms, Commit 13.0 vs 16.9 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- W1 declares a 25 s total budget for 20 open/edit/commit/close cycles; W2 uses a 15 s budget.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.

## Cleanup

COMPLETE
