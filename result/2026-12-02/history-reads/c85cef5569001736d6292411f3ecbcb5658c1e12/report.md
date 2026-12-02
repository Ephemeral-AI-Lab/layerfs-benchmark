# history-reads — 2026-12-02

**18 of 18 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `history-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Store | SQLite, `normal` profile, on the `docker` machine (built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB)) |
| Host load | 1-minute load average 1.08 → 0.98 |
| Free disk | host 1011.9 GB → 1011.9 GB; Docker 942.4 GiB → 942.4 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-store-calls/history-reads/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| H3 | `commit list s/p lane` | D=10 | 4.0 | 1 |
| H3 | `commit list s/p lane` | D=100 | 12.9 | 2 |
| H3 | `commit list s/p lane` | D=1000 | 48.9 | 13 |
| H4 | `commit diff s/p lane --from <first>` | D=10 | 21.5 | 1 |
| H4 | `commit diff s/p lane --from <first>` | D=100 | 89.5 | 4 |
| H4 | `commit diff s/p lane --from <first>` | D=1000 | 202.6 | 11 |
| H5 | `file history s/p lane <hot file>` | D=10 | 13.0 | 1 |
| H5 | `file history s/p lane <hot file>` | D=100 | 44.3 | 1 |
| H5 | `file history s/p lane <hot file>` | D=1000 | 453.8 | 3 |
| H6 | `file read s/p lane <file> --at <first>` | D=10 | 5.2 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=100 | 4.9 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=1000 | 4.4 | 1 |
| H7 | `commit get s/p <first>` | D=10 | 4.0 | 1 |
| H7 | `commit get s/p <first>` | D=100 | 3.4 | 1 |
| H7 | `commit get s/p <first>` | D=1000 | 3.9 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=10 | 9.7 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=100 | 48.9 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=1000 | 442.7 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | D=10 | D=100 | D=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| H3 | 4.0 | 12.9 | 48.9 | yes | grows with D, no faster |
| H4 | 21.5 | 89.5 | 202.6 | yes | grows with files changed, not with D |
| H5 | 13.0 | 44.3 | 453.8 | yes | grows with hot file edits only |
| H6 | 5.2 | 4.9 | 4.4 | no | flat |
| H7 | 4.0 | 3.4 | 3.9 | no | flat |
| H8 | 9.7 | 48.9 | 442.7 | yes | grows with hot file edits only |

## Observations

- H3 across D=10/100/1000: 4.0 / 12.9 / 48.9 ms (grows: yes; expected: grows with D, no faster).
- H4 across D=10/100/1000: 21.5 / 89.5 / 202.6 ms (grows: yes; expected: grows with files changed, not with D).
- H5 across D=10/100/1000: 13.0 / 44.3 / 453.8 ms (grows: yes; expected: grows with hot file edits only).
- H6 across D=10/100/1000: 5.2 / 4.9 / 4.4 ms (grows: no; expected: flat).
- H7 across D=10/100/1000: 4.0 / 3.4 / 3.9 ms (grows: no; expected: flat).
- H8 across D=10/100/1000: 9.7 / 48.9 / 442.7 ms (grows: yes; expected: grows with hot file edits only).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 against SQLite Store on built-in `docker` machine; all times are diagnostics with uncontrolled caches (INELIGIBLE).
- D=1000 rows declare up to 300 s host Store preparation budget before `store move s docker`.

## Cleanup

COMPLETE
