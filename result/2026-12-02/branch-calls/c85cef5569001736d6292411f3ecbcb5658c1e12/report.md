# branch-calls — 2026-12-02

**15 of 15 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `branch-calls`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Store | SQLite, `normal` profile, on the `docker` machine (built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB)) |
| Host load | 1-minute load average 0.99 → 1.05 |
| Free disk | host 1011.9 GB → 1011.9 GB; Docker 942.4 GiB → 942.4 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-store-calls/branch-calls/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| B1 | `branch fork s/p new main` | N=1 | 16.1 | 1 |
| B1 | `branch fork s/p new main` | N=100 | 12.1 | 1 |
| B1 | `branch fork s/p new main` | N=1000 | 7.5 | 1 |
| B3 | `branch publish s/p b1` | N=1 | 7.9 | 1 |
| B3 | `branch publish s/p b1` | N=100 | 11.3 | 1 |
| B3 | `branch publish s/p b1` | N=1000 | 7.7 | 1 |
| B5 | `branch list s/p` | N=1 | 5.3 | 1 |
| B5 | `branch list s/p` | N=100 | 7.3 | 2 |
| B5 | `branch list s/p` | N=1000 | 65.3 | 11 |
| B6 | `branch remove s/p b2` | N=1 | 8.1 | 1 |
| B6 | `branch remove s/p b2` | N=100 | 9.4 | 1 |
| B6 | `branch remove s/p b2` | N=1000 | 10.1 | 1 |
| B7 | `branch get s/p b1` | N=1 | 5.6 | 1 |
| B7 | `branch get s/p b1` | N=100 | 4.5 | 1 |
| B7 | `branch get s/p b1` | N=1000 | 4.2 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | N=1 | N=100 | N=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| B1 | 16.1 | 12.1 | 7.5 | yes | flat |
| B3 | 7.9 | 11.3 | 7.7 | no | flat |
| B5 | 5.3 | 7.3 | 65.3 | yes | grows with N only |
| B6 | 8.1 | 9.4 | 10.1 | no | flat |
| B7 | 5.6 | 4.5 | 4.2 | no | flat |

## Observations

- B1 across N=1/100/1000: 16.1 / 12.1 / 7.5 ms (grows: yes; expected: flat).
- B3 across N=1/100/1000: 7.9 / 11.3 / 7.7 ms (grows: no; expected: flat).
- B5 across N=1/100/1000: 5.3 / 7.3 / 65.3 ms (grows: yes; expected: grows with N only).
- B6 across N=1/100/1000: 8.1 / 9.4 / 10.1 ms (grows: no; expected: flat).
- B7 across N=1/100/1000: 5.6 / 4.5 / 4.2 ms (grows: no; expected: flat).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 against SQLite Store on built-in `docker` machine; all times are diagnostics with uncontrolled caches (INELIGIBLE).
- At N=1, B6 removes `b1` (only non-main branch present); at N=100 and N=1000, B6 removes `b2`. N=1000 declares up to 300 s preparation budget.

## Cleanup

COMPLETE
