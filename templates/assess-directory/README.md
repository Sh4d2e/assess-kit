# `.assess/` skeleton (copy-source manifest)

This directory is the source content `assess-init` scaffolds into a target
project's `.assess/`. It is not meant to be used directly from here.

| Target subfolder | Source of content |
|---|---|
| `.assess/integrations/` | Copied empty (placeholder for future provider/tool integration config) |
| `.assess/memory/` | Created empty; `constitution.md` and `log.jsonl` are written at runtime by `assess-constitution` and every mutating command, respectively |
| `.assess/scripts/` | A full copy of this repository's `scripts/{bash,powershell,python}/` tree (see [common.sh](../../scripts/bash/common.sh), [Common.psm1](../../scripts/powershell/Common.psm1), [assess_common.py](../../scripts/python/assess_common.py) and the per-command scripts), so the initialized project is self-contained and does not depend on the assess-kit installation path |
| `.assess/templates/` | A copy of [`templates/assess-directory/templates/`](./templates/) (this directory's `templates/` subfolder): `constitution.md`, `definition.md`, `elements.md`, `stride-table.md`, `diagrams-index.schema.json` |
| `.assess/workflows/` | Copied empty (placeholder for future multi-step workflow definitions) |

The copy is performed by `assess-init` (`scripts/{bash,powershell,python}/assess-init.*`).
