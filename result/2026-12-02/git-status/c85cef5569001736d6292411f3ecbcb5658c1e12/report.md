# git-status — 2026-12-02

**2 of 3 rows ran; 1 failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `git-status`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e`; daemon `34e8369c2a7d6922`; bundle `434511dc9bcdead2`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786` |
| Machine | built-in `docker`, 8 CPUs / 8 GB (x86_64 WSL2) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 0.52 → 1.12 |
| Free disk | host 1013.3 GB → 1012.1 GB; Docker 943.7 GiB → 942.6 GiB |
| Runner | `shared/` at `8087786`; `python3 fs-workspace-one-shot/git-status/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T7 | 1k | 69.7 | 224.2 | 10.7 | 5.0 |
| T7 | 10k | 47.5 | 2365.9 | 33.9 | 18.3 |
| T7 | 100k | failed | — | — | — |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T7 | Mount | 69.7 | 47.5 | — | no |
| T7 | Exec | 224.2 | 2365.9 | — | yes |
| T7 | Commit | 10.7 | 33.9 | — | yes |
| T7 | Unmount | 5.0 | 18.3 | — | yes |

## Observations

- T7 Mount across 1k/10k/100k: 69.7 / 47.5 / — ms (grows with size: no).
- T7 `git status --porcelain` Exec across 1k/10k/100k: 224.2 / 2365.9 / — ms (grows with size: yes).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| T7 | 100k | failed: exit -1 | workspace exec: timeout after 25s |

## Limitations

- Run on local x86_64 WSL2 with native Docker (`linux/amd64` `layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k row declares up to 300 s Store preparation budget and 25 s execution budget.

## Cleanup

INCOMPLETE:
- T7/100k: workspace `sbgitstt7100k8afc1621:lane` ({"error":"Busy","message":"Workspace sbgitstt7100k8afc1621:/layerfs/workspaces/lane still runs 1 command(s): cancel them with workspace.cancel, or pass force: true to cancel them first","running":["exec-a094fc148747c7d6"]})
- T7/100k: sandbox `sbgitstt7100k8afc1621` ({"error":"Busy","message":"Sandbox sbgitstt7100k8afc1621 still runs 1 command(s): cancel them with workspace.cancel, or pass force: true to cancel them first","running":["exec-a094fc148747c7d6"]})
- T7/100k: store `sgitstt7100k8afc1621` ({"error":"InUse","message":"Store sgitstt7100k8afc1621 has running Sandboxes: sbgitstt7100k8afc1621","fix":"layerfs sandbox remove sbgitstt7100k8afc1621","sandboxes":["sbgitstt7100k8afc1621"]})
