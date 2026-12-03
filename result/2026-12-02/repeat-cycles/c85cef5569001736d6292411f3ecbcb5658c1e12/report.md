# repeat-cycles — 2026-12-02

**2 of 2 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `repeat-cycles`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 1.05 → 1.05 |
| Free disk | host 1012.1 GB → 1012.1 GB; Docker 942.6 GiB → 942.6 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-workspace-lifecycle/repeat-cycles/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| W1 | 20 cycles, total | 121.3 | 144.3 | 124.9 | 75.0 |
| W2 | 20 cycles, total | 32.6 | 152.1 | 123.8 | 4.6 |

Each time above is the sum over all cycles, not one call; the Cycles tables give each call.

### Cycles

#### W1

| Cycle | Mount | Exec | Commit | Unmount |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 28.6 | 13.1 | 10.5 | 5.3 |
| 2 | 6.4 | 7.0 | 6.5 | 3.5 |
| 3 | 4.9 | 8.6 | 6.2 | 3.8 |
| 4 | 5.7 | 6.9 | 7.5 | 4.2 |
| 5 | 5.8 | 10.0 | 6.8 | 3.9 |
| 6 | 5.2 | 6.5 | 6.4 | 4.4 |
| 7 | 4.6 | 6.8 | 7.2 | 4.1 |
| 8 | 5.3 | 7.8 | 6.6 | 4.1 |
| 9 | 5.1 | 7.2 | 6.8 | 3.4 |
| 10 | 4.2 | 6.4 | 5.4 | 3.5 |
| 11 | 4.4 | 7.0 | 5.1 | 3.2 |
| 12 | 5.0 | 7.6 | 5.3 | 3.9 |
| 13 | 4.7 | 5.9 | 5.6 | 3.6 |
| 14 | 4.4 | 5.9 | 6.4 | 3.6 |
| 15 | 4.6 | 7.4 | 6.1 | 3.2 |
| 16 | 4.5 | 7.7 | 5.3 | 3.4 |
| 17 | 4.9 | 5.6 | 5.5 | 3.6 |
| 18 | 4.4 | 5.7 | 5.3 | 3.6 |
| 19 | 4.3 | 5.6 | 5.1 | 3.5 |
| 20 | 4.3 | 5.7 | 5.2 | 3.3 |

Cycle 20 against cycle 2: Mount: 4.3 ms vs 6.4 ms; Exec: 5.7 ms vs 7.0 ms; Commit: 5.2 ms vs 6.5 ms; Unmount: 3.3 ms vs 3.5 ms.

#### W2

| Cycle | Mount | Exec | Commit | Unmount |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 32.6 | 15.4 | 7.8 | — |
| 2 | — | 9.2 | 5.9 | — |
| 3 | — | 7.5 | 6.4 | — |
| 4 | — | 11.2 | 8.3 | — |
| 5 | — | 10.2 | 8.1 | — |
| 6 | — | 9.4 | 6.0 | — |
| 7 | — | 6.3 | 6.1 | — |
| 8 | — | 7.5 | 5.9 | — |
| 9 | — | 6.0 | 5.9 | — |
| 10 | — | 6.7 | 5.4 | — |
| 11 | — | 6.5 | 4.7 | — |
| 12 | — | 5.8 | 5.7 | — |
| 13 | — | 5.4 | 5.3 | — |
| 14 | — | 6.2 | 5.1 | — |
| 15 | — | 6.9 | 6.3 | — |
| 16 | — | 6.0 | 7.5 | — |
| 17 | — | 6.2 | 6.5 | — |
| 18 | — | 6.2 | 5.9 | — |
| 19 | — | 7.4 | 4.8 | — |
| 20 | — | 5.9 | 6.1 | 4.6 |

Cycle 20 against cycle 2: Exec: 5.9 ms vs 9.2 ms; Commit: 6.1 ms vs 5.9 ms; Unmount: 4.6 ms vs — ms.

## Observations

- W1 cycle 20 vs cycle 2: Exec 5.7 vs 7.0 ms, Commit 5.2 vs 6.5 ms, Mount 4.3 vs 6.4 ms, Unmount 3.3 vs 3.5 ms.
- W2 cycle 20 vs cycle 2: Exec 5.9 vs 9.2 ms, Commit 6.1 vs 5.9 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 with native Docker (`linux/amd64` `layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- W1 declares a 25 s total budget for 20 open/edit/commit/close cycles; W2 uses a 15 s budget.

## Cleanup

COMPLETE
