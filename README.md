# layerfs-benchmark

Benchmarks for [LayerFS](https://github.com/Ephemeral-AI-Lab/layerfs), each
with its latest published run. Read [AGENTS.md](AGENTS.md) before running any
of them.

Each benchmark belongs to one **group** and lists what it **measures**:
`correctness` (behaves as it should, PASS/FAIL), `speed` (operation times),
`storage` (bytes stored per byte written) or `recovery` (survives failures
and restores intact). Speed timings are diagnostic unless a report says
otherwise. A benchmark's README has its setup and every past run.

**The filesystem benchmarks are being rebuilt from scratch for LayerFS 2.0**
([#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29)). The
earlier suites and their shared runner are archived in
`.archive/filesystem-2026-12-02/`; their published reports stay in `result/`.
Start a new suite from its batch issue, not from the archive.

<!-- index:begin -->
## Transfer

Connect: moving Stores between a home and a bucket.

| Benchmark | Measures | What it checks | Latest run |
| --- | --- | --- | --- |
| [backup-verify](backup-verify/) | correctness, recovery | backup and restore on MinIO and R2 under failures | 2026-11-06 · `7691ac20` · Outcome: PASS on MinIO, 51 of 51 checks: schema v2 Stores round-trip, and a schema v1 backup is refused at open until migrated · [report](result/2026-11-06/backup-verify/7691ac20b0a8c8b741dd2b701e7aa77b63aaa8a3/report.md) |
| [store-transfer](store-transfer/) | correctness, recovery, speed | moving a SQLite Store between a home and a machine | 2026-11-08 · `ab4c1a47` · Outcome: PASS on every Store-transfer route, refusal, recovery path and the guide at layerfs `ab4c1a4712` (Ephemeral-AI-Lab/layerfs#617, merged into `layerfs_v2_0_0` as `716197c499` with the same tree), and every Apple Container pull now succeeds on its first attempt · [report](result/2026-11-08/store-transfer/ab4c1a4712ec0e4d032a2ac341638053a02e2c91/report.md) |

## Qualification

Doctor and API route checks against a real home.

| Benchmark | Measures | What it checks | Latest run |
| --- | --- | --- | --- |
| [doctor-integration](doctor-integration/) | correctness | backend correctness qualification | 2026-11-08 · `89c4e528` · Outcome: PASS for Doctor integration on the current v2 target · [report](result/2026-11-08/doctor-integration/89c4e5282883af343116cd7a362902f369f8c5a1/report.md) |
| [doctor-postgresql](doctor-postgresql/) | correctness | PostgreSQL Doctor backend qualification | 2026-11-08 · `c011512b` · PASS: 27 PostgreSQL Doctor backend tests passed against actual owned PostgreSQL 17.11 primary/physical-standby fixtures, including TLS, corruption, privileges and cancellation · [report](result/2026-11-08/doctor-postgresql/c011512bc129803215e33d0b7f93ac1becccc68a/report.md) |
| [doctor-runtime](doctor-runtime/) | correctness | real Doctor runtime and S3 qualification | 2026-11-08 · `6b964078` · PASS — B6 Doctor expectations passed, including the integrated Linux worker and full/quick SQLite routes; an independent native NFS teardown failure remains preserved in issue #136 · [report](result/2026-11-08/doctor-runtime/6b9640783c4652b7ad662d9610ab8a89670a7d85/report.md) |
| [sdk-branch-file](sdk-branch-file/) | correctness | saved branch/file API route conformance | 2026-11-08 · `91a59406` · PASS: all 101 CLI-only qualification operations and 588 separate product front-end outcomes passed on final source across native SQLite, native PostgreSQL and worker SQLite · [report](result/2026-11-08/sdk-branch-file/91a5940605576322255a722663a6b956acd0b1c5/report.md) |
<!-- index:end -->

## Layout

| Path | What it is |
| --- | --- |
| `<benchmark>/` | one benchmark: README, harness, cases |
| [image/](image/) | the campaign's one Sandbox image, `layerfs-bench:v2`: build it from the remote (see its Dockerfile) |
| [tools/](tools/) | the index script and repository checks |
| [result/](result/README.md) | published reports, `result/<date>/<benchmark>/<full LayerFS commit>/report.md`, and the rules for them |
| `.archive/filesystem-2026-12-02/` | the filesystem suites and their shared runner before the 2.0 rebuild; frozen |
| `.archive/` (other folders) | retired suites and released data from before 2026-11-06; frozen |
| `fs-bench-pro/` | frozen and broken (owner, 2026-10-18); not indexed |

The tables above are generated. After publishing a report, run
`python3 tools/readme_index.py`; `--check` reports stale tables.
