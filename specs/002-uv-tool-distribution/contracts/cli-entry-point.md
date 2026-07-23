# Contract: `assess` Installed CLI Entry Point

This contract covers only what this feature adds: the top-level `assess`
command's subcommand routing and version reporting. Each subcommand's own
argument list, JSON stdout shape, and exit codes are defined by feature
001's [`../../001-base/contracts/cli-commands.md`](../../001-base/contracts/cli-commands.md)
and are **not redefined here** — this feature's contract obligation is that
dispatch is transparent: `assess <subcommand> [args...]` behaves exactly as
`python scripts/python/assess_<subcommand>.py [args...]` would.

## Command mapping

| `assess` subcommand | Dispatches to (feature 001) |
|---|---|
| `assess init` | `scripts/python/assess_init.py` |
| `assess provider-select` | `scripts/python/assess_provider_select.py` |
| `assess constitution` | `scripts/python/assess_constitution.py` |
| `assess define` | `scripts/python/assess_define.py` |
| `assess diagram` | `scripts/python/assess_diagram.py` |
| `assess review` | `scripts/python/assess_review.py` |
| `assess stride` | `scripts/python/assess_stride.py` |

All flags accepted by each underlying module (`--project-root`,
`--provider`, `--description`, `--framework`, `--open-question`,
`--answer`, `--file`, `--type`, `--element`, `--finding`, `--principles`,
`--principles-file`, `--bump`) are forwarded unchanged after the
subcommand name, e.g.:

```bash
assess define --project-root . --description "..." --framework PCI-DSS
```

is exactly equivalent to:

```bash
python scripts/python/assess_define.py --project-root . --description "..." --framework PCI-DSS
```

## `assess --version` / `assess -V`

**Not part of feature 001** (the raw scripts have no version concept — a
script IS the checkout it came from). This feature adds it.

**stdout**: a single line, the resolved package version (the Git tag it was
built from, without the `v` prefix stripped unless the tag itself omits
it — whatever `hatch-vcs` resolves, printed as-is):

```text
0.1.0
```

**Exit code**: `0`.

## Unknown subcommand

**stderr**: argparse's standard "invalid choice" error listing the valid
subcommands.

**Exit code**: `2` (argparse's own convention for a usage error — distinct
from this project's own `EXIT_BLOCKED = 2` used *within* a valid
subcommand's execution; at the top-level dispatch layer, exit code `2` here
means "you typed something argparse couldn't parse," not "a precondition
was unmet").

## Parity requirement

For every subcommand and every argument combination, `assess <subcommand>
[args]` MUST produce byte-identical stdout and the same exit code as
`python scripts/python/assess_<subcommand>.py [args]` run directly. This is
verified by `tests/contract/test_cli_dispatch.py` (Project Structure),
which runs the same fixture scenarios already used in feature 001's
per-command contract tests through both invocation paths and asserts they
match.
