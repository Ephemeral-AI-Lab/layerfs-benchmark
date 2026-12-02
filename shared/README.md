# shared

The single runner every suite in the LayerFS 2.0 benchmark campaign uses
([layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218)).
Written from scratch on the 2.0 public CLI contract with zero retries, strict
owned-resource cleanup auditing, and template-faithful Markdown reporting.

## Modules (`src/`)

- `cli.py`: public `layerfs` CLI wrapper (absolute path, argument arrays, JSON
  parsing, cursor pagination, dual CLI + Exec `exit_code` checks, host load &
  free disk probe).
- `resources.py`: per-row owned resource tracker (`workspaces`, `sandboxes`,
  `stores`) and reverse-order cleanup auditor (`COMPLETE` / `INCOMPLETE`).
- `generators.py`: deterministic (`seed = 1`) dataset and starting-state
  builders (`openssl enc -aes-128-ctr` large files, tiny-file trees, shared
  pseudo-source tree and seeded 5-op edit generator, host-side Store prep).
- `runner.py`: all five execution row shapes (one-shot Workspace speed,
  repeated cycles, concurrent commits, single Store call, untimed Store bytes
  probe).
- `report.py`: `#218` size-growth classifier (`>2×` and `>5 ms`) and report
  renderers for `workspace-speed.md`, `call-speed.md`, and `storage.md`.

## Tests (`tests/`)

Run unit tests with:

```bash
python3 -m unittest discover -s shared/tests -p 'test_*.py' -v
```
