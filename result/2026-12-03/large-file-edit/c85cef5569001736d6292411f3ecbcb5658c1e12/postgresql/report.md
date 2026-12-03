# large-file-edit — 2026-12-03

**10 of 10 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `large-file-edit`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.08 → 0.54 |
| Free disk | host 1009.6 GB → 1009.5 GB; Docker 940.3 GiB → 940.2 GiB |
| Wall time | 20.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-workspace-one-shot/large-file-edit/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| E1 | 1 MiB | 115.1 | 17.7 | 24.4 | 7.8 |
| E1 | 100 MiB | 93.6 | 11.9 | 31.4 | 5.5 |
| E2 | 1 MiB | 150.6 | 15.0 | 38.7 | 6.8 |
| E2 | 100 MiB | 103.3 | 11.1 | 34.9 | 10.5 |
| E3 | 1 MiB | 122.6 | 103.5 | 62.6 | 8.1 |
| E3 | 100 MiB | 154.0 | 2380.2 | 184.4 | 22.3 |
| E4 | 1 MiB | 161.9 | 41.7 | 31.7 | 6.3 |
| E4 | 100 MiB | 96.4 | 2437.9 | 181.6 | 18.5 |
| E5 | 1 MiB | 133.8 | 17.6 | 49.8 | 10.7 |
| E5 | 100 MiB | 191.5 | 15.3 | 56.8 | 13.9 |

## Observations

- E1 Commit: 1 MiB 24.4 ms vs 100 MiB 31.4 ms (Exec: 17.7 ms vs 11.9 ms).
- E2 Commit: 1 MiB 38.7 ms vs 100 MiB 34.9 ms (Exec: 15.0 ms vs 11.1 ms).
- E5 Commit: 1 MiB 49.8 ms vs 100 MiB 56.8 ms (Exec: 17.6 ms vs 15.3 ms).
- E3 full-file editor save Exec: 1 MiB 103.5 ms vs 100 MiB 2380.2 ms (Commit: 62.6 ms vs 184.4 ms).
- E4 full-file editor save Exec: 1 MiB 41.7 ms vs 100 MiB 2437.9 ms (Commit: 31.7 ms vs 181.6 ms).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- One sample per row, executed serially on independent per-row Stores; read-only input folders (`big` + `patch`) reused before `project init`.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.

## Cleanup

COMPLETE
