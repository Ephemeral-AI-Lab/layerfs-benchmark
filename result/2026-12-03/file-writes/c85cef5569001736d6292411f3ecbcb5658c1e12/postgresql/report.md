# file-writes — 2026-12-03

**10 of 10 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-writes`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.96 → 0.90 |
| Free disk | host 1009.4 GB → 1009.4 GB; Docker 940.1 GiB → 940.1 GiB |
| Wall time | 36.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-store-calls/file-writes/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FW1 | `file write s/p lane /new.txt (4 KiB stdin)` | 10k | 183.6 | 1 |
| FW2 | `file edit s/p lane /d000/f001.py --old-string S --new-string S2` | 10k | 136.8 | 1 |
| FW3 | `file edit s/p lane /big.txt --old-string S --new-string S2` | 10k | 5637.1 | 1 |
| FW4 | `file rm s/p lane /d000/f001.py` | 10k | 105.2 | 1 |
| FW5 | `file rm s/p lane /bulk --recursive` | 10k | 250.9 | 1 |
| FW6 | `file mkdir s/p lane /p1/.../p50` | 10k | 100.5 | 1 |
| FW7 | `file mv s/p lane /d000/f001.py /d000/f001_moved.py` | 10k | 89.8 | 1 |
| FW8 | `file mv s/p lane /bulk /bulk2` | 10k | 93.6 | 1 |
| FW9 | `file cp s/p lane /bulk /bulk3` | 10k | 1048.3 | 1 |
| FW10 | `file apply s/p lane --from changes.json (100 changes)` | 10k | 139.6 | 1 |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FW2 / FW3 | 136.8 | 5637.1 | 0.02× | an edit in a 100 MiB file against one in a small file |
| FW4 / FW5 | 105.2 | 250.9 | 0.42× | removing a 1,000-file folder against one file |
| FW7 / FW8 | 89.8 | 93.6 | 0.96× | moving a 1,000-file folder against one file |

## Observations

- FW3 (100 MiB `big.txt` edit) 5637.1 ms vs FW2 (small file edit) 136.8 ms (41.20×).
- 1,000-file `bulk/` operations: FW5 (`rm --recursive`) 250.9 ms vs FW4 (single `rm`) 105.2 ms (2.38×); FW8 (`mv`) 93.6 ms vs FW7 89.8 ms (1.04×); FW9 (`cp`) 1048.3 ms.
- FW10 (100-change `file apply`): 139.6 ms; FW1 (4 KiB stdin `file write`): 183.6 ms; FW6 (50-level `mkdir`): 100.5 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB); Store: PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`); all times are diagnostics with uncontrolled caches (INELIGIBLE).
- Every row starts from its own independent Store (`10k` tree + 100 MiB `big.txt` + 1,000-file `bulk/`) and writes on `lane`.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Direct Store calls (`fs-store-calls`) run in the CLI's own process against the PostgreSQL server; on SQLite they go through the `docker` machine's worker. Those tables compare different routes.

## Cleanup

COMPLETE
