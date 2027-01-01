# CFSG-build-kit

Tooling and verified slices for working with the [AxiomMath CFSG formalization](https://github.com/AxiomMath/CFSG)
(Classification of Finite Simple Groups in Lean 4) **independently of its published Lake cache**.

## Contents

- `tools/g_closure.py` — import-closure analyzer: given a workspace (or module list) and CFSG sources,
  computes the transitive import closure restricted to the CFSG libraries (`CFSG`, `Certificates`,
  `Comparator`, `TauCeti`, `Stacks`) and intersects it with a list of "problem" modules (default:
  the modules that fail to restore from the published CFSG cache; see `slices/restore_failed_modules.txt`
  (201 modules observed on the evaluation server for CFSG rev `b78a4e29`) and `slices/panic_modules.txt`
  (18 modules that merely log non-fatal `ExplicitBoxing` panic lines while building from source).
  The closure calculation mirrors what `lean-eval`'s `fetch_dependency_caches.py` restores.
- `slices/` — manifests of verified module closures:
  - `five_transitive_modules.txt` / `five_transitive_files.txt` — 1801-module closure of
    `CFSG.Permutation.FiveTransitive` at CFSG rev `b78a4e29` (Lean v4.36.0);
  - `five_transitive_sparse.txt` — sparse-checkout patterns for that closure;
  - `restore_failed_modules.txt` — 201 modules reported `target is out-of-date and needs to be rebuilt`
    during server restore on 2026-12-26 (all directly import `TauCeti`);
  - `panic_modules.txt` — the 18 modules that print non-fatal `ExplicitBoxing` panic lines when rebuilt.
- `scripts/setup_workspace.sh` — creates a pinned Lean workspace (v4.36.0, mathlib `fc4f59e5`,
  TauCeti `d91980bd`, CFSG `b78a4e29`) with sparse CFSG sources; fits a GitHub-hosted runner disk.
- `scripts/build_slice.sh` — builds a CFSG module/slice from source (with mathlib cache restore).
- `.github/workflows/build-five-transitive.yml` — CI job building the FiveTransitive slice from source.
- `lean/SpreadDerivedAbelian.lean` — verified structural lemmas for finite groups whose nontrivial
  quotients are cyclic (used when reducing the spread theorem's WallB3).
- `docs/BUILD_NOTES.md` — practical notes: cache-restore pitfalls, non-fatal compiler panics,
  and missing input-hash entries in the published CFSG cache.

## Quick start

```bash
cd CFSG-build-kit
bash scripts/setup_workspace.sh ws
bash scripts/build_slice.sh CFSG.Permutation.FiveTransitive ws
```

Requirements: `git`, `elan` with Lean `v4.36.0` (`curl https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh -s -- -y --default-toolchain leanprover/lean4:v4.36.0`),
about 10–12 GB free disk, and ≥ 8 GB RAM for the build.

## Notes

- CFSG is Apache-2.0; only manifest files and build scripts live here, sources are fetched on demand.
- `tools/g_closure.py` is tested (`pytest tests/test_g_closure.py`).
