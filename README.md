# CFSG-build-kit

Tooling and verified slices for working with the [AxiomMath CFSG formalization](https://github.com/AxiomMath/CFSG)
(Classification of Finite Simple Groups in Lean 4) **independently of its published Lake cache**.

Target profile: Lean `v4.36.0`, CFSG `b78a4e29`, mathlib `fc4f59e5`, TauCeti `d91980bd` (the pins used by the
[lean-eval](https://lean-lang.org/eval/formalization-evaluation/) evaluation server).

## Why

The published CFSG cache for `b78a4e29` was produced with stale TauCeti traces. On the evaluation server
the restore fails with `target is out-of-date and needs to be rebuilt` for 201 modules, and a full local
restore shows that roughly **half of the transitive closure cannot be fetched** and has to be compiled.
Details: `docs/BUILD_NOTES.md` §2, §8. This kit builds what the cache cannot provide, from source.

## Contents

| Path | Purpose |
|---|---|
| `tools/g_closure.py` | Import closure of a workspace/module list over CFSG sources; reports modules from a blocker list (default: the 201 non-restorable modules) that the closure hits. |
| `tools/gen_sparse.py` | Generates `slices/sparse_<pack>.txt` for a pack: closure sources + every touched `precompileModules` library + referenced data files. |
| `packs/*.txt` | Build targets, one module per line. 27 packs covering ~all of CFSG; `restore-gap` = the 201 modules the cache does not restore. |
| `slices/` | Sparse-checkout lists per pack; `restore_failed_modules.txt` (201, restore blockers) and `panic_modules.txt` (18, non-fatal compiler `PANIC` lines only — informational). |
| `scripts/setup_workspace.sh` | Pinned workspace with a sparse CFSG checkout (`PACK=<pack>` imports all pack targets into `Slice.lean`). |
| `scripts/build_slice.sh` | Builds the pack (`Slice`) or a single module from source; log `build-<PACK>.log`. |
| `scripts/make_port_ws.sh` | Local verification workspace for a lean-eval port: real `Comparator.Solution` from CFSG, pinned packages by symlink, `AxCheck.lean` for `#print axioms`. |
| `.github/workflows/` | `smoke` (tests + shellcheck, on every push), `build-slice-matrix` (15 packs; on `workflow_dispatch`, relevant paths, weekly), `build-pack` (any single pack on demand), `build-five-transitive`. |
| `lean/spread/` | Reference Lean file for the `annals_spread_of_a_finite_group` task (not part of any build). |
| `docs/BUILD_NOTES.md`, `STATUS.md` | Pitfalls and what has been verified where. |
| `manifests/lake-manifest-v436.json` | Full dependency manifest of the server profile. |

## Quick start

```bash
git clone https://github.com/Assistentus/CFSG-build-kit && cd CFSG-build-kit
PACK=five-transitive bash scripts/setup_workspace.sh ws     # shallow mathlib/TauCeti, sparse CFSG
bash scripts/build_slice.sh Slice ws                        # from source; >= 8 GB RAM
```

Build one module anywhere in CFSG instead:

```bash
bash scripts/setup_workspace.sh ws                           # default sparse list = five-transitive closure
bash scripts/build_slice.sh CFSG.Permutation.FiveTransitive ws
```

Check whether a submission's closure hits non-restorable modules (needs a full CFSG checkout):

```bash
python3 tools/g_closure.py --ws path/to/workspace --cfsg path/to/CFSG --json
```

Regenerate a sparse list after editing a pack (from the repository root):

```bash
python3 tools/gen_sparse.py <pack> --cfsg-root path/to/CFSG
```

Tests (no network): `python3 -m pytest tests -q`; shell: `shellcheck -S warning scripts/*.sh`.

Requirements: `git`, `elan` with Lean `v4.36.0`, ~12 GB free disk for a slice, >= 8 GB RAM
(heavy `CFSG.Dihedral.*` and `Certificates.Kernel.LyFiveL1.*` modules need >16 GB — see `docs/BUILD_NOTES.md` §6, §8).

## What is verified where

See `STATUS.md`. Short version: 21 of 22 original packs build on a 16 GB GitHub runner; the heavy Dihedral
subset, the 201 `restore-gap` modules and the `FiveTransitive` slice are built locally under the exact server
pin with clean `#print axioms` for the FiveTransitive classification theorems.

## Notes

- CFSG is Apache-2.0; only manifest files and build scripts live here, sources are fetched on demand.
- No submissions are made from this repository; it is a build/verification toolkit.
