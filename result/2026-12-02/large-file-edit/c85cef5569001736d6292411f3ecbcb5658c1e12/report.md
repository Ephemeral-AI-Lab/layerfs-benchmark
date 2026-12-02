# large-file-edit — 2026-12-02

**10 of 10 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `large-file-edit`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 0.02 → 0.47 |
| Free disk | host 1014.0 GB → 1013.9 GB; Docker 944.4 GiB → 944.3 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-workspace-one-shot/large-file-edit/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| E1 | 1 MiB | 26.1 | 12.6 | 7.3 | 4.8 |
| E1 | 100 MiB | 43.0 | 9.4 | 11.0 | 7.0 |
| E2 | 1 MiB | 34.5 | 9.4 | 8.5 | 3.6 |
| E2 | 100 MiB | 44.3 | 8.7 | 8.8 | 5.3 |
| E3 | 1 MiB | 30.1 | 44.6 | 8.8 | 5.0 |
| E3 | 100 MiB | 32.6 | 2241.8 | 158.4 | 19.2 |
| E4 | 1 MiB | 37.0 | 38.1 | 8.1 | 3.6 |
| E4 | 100 MiB | 31.2 | 2070.3 | 157.6 | 17.5 |
| E5 | 1 MiB | 55.2 | 18.0 | 14.2 | 10.1 |
| E5 | 100 MiB | 48.4 | 10.7 | 8.6 | 5.8 |

## Observations

- E1 Commit: 1 MiB 7.3 ms vs 100 MiB 11.0 ms (Exec: 12.6 ms vs 9.4 ms).
- E2 Commit: 1 MiB 8.5 ms vs 100 MiB 8.8 ms (Exec: 9.4 ms vs 8.7 ms).
- E5 Commit: 1 MiB 14.2 ms vs 100 MiB 8.6 ms (Exec: 18.0 ms vs 10.7 ms).
- E3 full-file editor save Exec: 1 MiB 44.6 ms vs 100 MiB 2241.8 ms (Commit: 8.8 ms vs 158.4 ms).
- E4 full-file editor save Exec: 1 MiB 38.1 ms vs 100 MiB 2070.3 ms (Commit: 8.1 ms vs 157.6 ms).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 with native Docker (`linux/amd64` `layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- One sample per row, executed serially on independent per-row Stores; read-only input folders (`big` + `patch`) reused before `project init`.

## Cleanup

COMPLETE
