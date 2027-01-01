# CFSG-build-kit

Tooling and verified slices for working with the [AxiomMath CFSG formalization](https://github.com/AxiomMath/CFSG)
(Classification of Finite Simple Groups in Lean 4) **independently of its published Lake cache**.

## Contents

- `tools/g_closure.py` — import-closure analyzer: given a workspace (or module list) and CFSG sources,
  computes the transitive import closure restricted to the CFSG libraries (`CFSG`, `Certificates`,
  `Comparator`, `TauCeti`, `Stacks`) and intersects it with a list of "problem" modules (default:
  the 18 modules that make Lean's compiler panic during cache restore; see `slices/panic_modules.txt`).
  This mirrors what `lean-eval`'s `fetch_dependency_caches.py` restores.
- `slices/` — manifests of verified module closures:
  - `five_transitive_modules.txt` / `five_transitive_files.txt` — 1801-module closure of
    `CFSG.Permutation.FiveTransitive` at CFSG rev `b78a4e29` (Lean v4.36.0);
  - `five_transitive_sparse.txt` — sparse-checkout patterns for that closure;
  - `panic_modules.txt` — the 18 modules that trigger the `ExplicitBoxing` panic when rebuilt.
- `scripts/setup_workspace.sh` — creates a pinned Lean workspace (v4.36.0, mathlib `fc4f59e5`,
  TauCeti `d91980bd`, CFSG `b78a4e29`) with sparse CFSG sources; fits a GitHub-hosted runner disk.
- `scripts/build_slice.sh` — builds a CFSG module/slice from source (with mathlib cache restore).
- `.github/workflows/build-five-transitive.yml` — CI job building the FiveTransitive slice from source.
- `lean/SpreadDerivedAbelian.lean` — verified structural lemmas for finite groups whose nontrivial
  quotients are cyclic (used when reducing the spread theorem's WallB3).
- `docs/BUILD_NOTES.md` — practical notes: cache-restore pitfalls, non-fatal compiler panics,
  trace-hash mismatches observed between the published CFSG cache and restored TauCeti artifacts.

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
