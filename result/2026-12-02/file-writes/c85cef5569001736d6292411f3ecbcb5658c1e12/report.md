# file-writes — 2026-12-02

**10 of 10 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-writes`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Store | SQLite, `normal` profile, on the `docker` machine (built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB)) |
| Host load | 1-minute load average 0.99 → 0.99 |
| Free disk | host 1010.4 GB → 1010.4 GB; Docker 941.0 GiB → 941.0 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-store-calls/file-writes/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FW1 | `file write s/p lane /new.txt (4 KiB stdin)` | 10k | 25.9 | 1 |
| FW2 | `file edit s/p lane /d000/f001.py --old-string S --new-string S2` | 10k | 17.0 | 1 |
| FW3 | `file edit s/p lane /big.txt --old-string S --new-string S2` | 10k | 1569.6 | 1 |
| FW4 | `file rm s/p lane /d000/f001.py` | 10k | 20.9 | 1 |
| FW5 | `file rm s/p lane /bulk --recursive` | 10k | 182.4 | 1 |
| FW6 | `file mkdir s/p lane /p1/.../p50` | 10k | 40.5 | 1 |
| FW7 | `file mv s/p lane /d000/f001.py /d000/f001_moved.py` | 10k | 14.9 | 1 |
| FW8 | `file mv s/p lane /bulk /bulk2` | 10k | 15.5 | 1 |
| FW9 | `file cp s/p lane /bulk /bulk3` | 10k | 214.7 | 1 |
| FW10 | `file apply s/p lane --from changes.json (100 changes)` | 10k | 82.8 | 1 |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FW2 / FW3 | 17.0 | 1569.6 | 0.01× | an edit in a 100 MiB file against one in a small file |
| FW4 / FW5 | 20.9 | 182.4 | 0.11× | removing a 1,000-file folder against one file |
| FW7 / FW8 | 14.9 | 15.5 | 0.96× | moving a 1,000-file folder against one file |

## Observations

- FW3 (100 MiB `big.txt` edit) 1569.6 ms vs FW2 (small file edit) 17.0 ms (92.33×).
- 1,000-file `bulk/` operations: FW5 (`rm --recursive`) 182.4 ms vs FW4 (single `rm`) 20.9 ms (8.73×); FW8 (`mv`) 15.5 ms vs FW7 14.9 ms (1.04×); FW9 (`cp`) 214.7 ms.
- FW10 (100-change `file apply`): 82.8 ms; FW1 (4 KiB stdin `file write`): 25.9 ms; FW6 (50-level `mkdir`): 40.5 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 against SQLite Store on built-in `docker` machine; all times are diagnostics with uncontrolled caches (INELIGIBLE).
- Every row starts from its own independent Store (`10k` tree + 100 MiB `big.txt` + 1,000-file `bulk/`) and writes on `lane`.

## Cleanup

COMPLETE
