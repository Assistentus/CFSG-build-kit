# Build status

Verified 2026-12-31/2027-01-01 on Lean v4.36.0 (CFSG `b78a4e29`, mathlib `fc4f59e5`, TauCeti `d91980bd`).

## Locally verified
- `CFSG.Permutation.FiveTransitive`: 11511 jobs, rc=0, 1798/1798 oleans; `#print axioms`
  of the two main classification theorems: only `propext`, `Classical.choice`, `Quot.sound`.
- `g_closure.py` tests: 3 passed.

## GitHub Actions verified (from-source builds; `runs-on: ubuntu-latest`, 16 GB)
- Matrix 14 packs: 13 built successfully (`five-transitive`, `perm-extra`, `feit-thompson`,
  `alternating`, `third-party`, `blueprint`, `char-a`, `char-b`, `classical-a`, `linear-a`,
  `group-a`, `group-b`, `group-c`); `dihedral-a` original failed on runner memory and was split.
- Extra packs: `extra-01`, `extra-02` built successfully.
- Leaf packs: `leaf-01` ... `leaf-06` built successfully.
- Dihedral split: `dihedral-a` (108 targets, 998-module closure) built successfully;
  `dihedral-b`, `dihedral-b1`, `dihedral-b1a`, `dihedral-b2` fail with runner shutdown
  (exit 143) on the heavy `ASevenNormalizerCosetData` / `OriginalCosetModel` cluster;
  they need >16 GB RAM or a cache (see `docs/BUILD_NOTES.md` §6).

## Cache restore defect (server side)
Published CFSG cache b78a has 201 modules missing input-hash entries (all directly import
`TauCeti.*`); likely built with old TauCeti `1f9b4414` traces while manifest pins `d91980bd`
(163/196 imported TauCeti modules differ). Documented in `docs/BUILD_NOTES.md` §2–3.

## Local completion of the heavy Dihedral subset (2027-01-01)

All 11 targets of `dihedral-b` were built locally under Lean v4.36.0 / CFSG `b78a4e29`
(`ASevenCyclingWords`, `ASevenOneCycleFixedKernel`, `ASevenOriginalFourgroupLabels`,
`ASevenNormalizerCosetData`, `ASevenNormalizerOddCore`, `OriginalASevenSylowAlignment`,
`OriginalCosetBounds`, `OriginalCosetInvolutions`, `OriginalCosetModel`, `OriginalCosetNormalizer`,
`OriginalNormalizerFourgroup`): 18,751 build jobs, `rc=0`, 11/11 `.olean` present, ~32 minutes.
Used `LEAN_NUM_THREADS=1` in a scope `MemoryMax=24G / MemorySwapMax=40G` with a 32 GB disk swap file
(`/mnt/data/q-swap.img`) to absorb the memory peak (up to ~7.6 GB swapped) without OOM.

## restore-gap: all 201 cache-missing modules built from source (2027-01-01)

Pack `restore-gap` (201 targets, 3147-module closure): locally **201/201** `.olean` under
Lean v4.36.0, peak ~10 GB RAM, no OOM (198 from a thin workspace, 3 rebuilt from the CFSG root
because of the `#load_decls` cwd gotcha, see `docs/BUILD_NOTES.md` §8).
The 201 are only the **direct** TauCeti importers that fail. A full local restore
(`lake build +CFSG.Certified.Classification` with the Lake artifact cache enabled, 2027-01-01/02)
shows that Lake also **compiles from source roughly half of the transitive closure** (6k+ of the
first 13.6k modules traversed; 48k jobs discovered and counting) because the stale TauCeti traces
propagate through import hashes. So a complete from-source-capable environment is needed, not
just the 201. Heavy `Certificates.Kernel.LyFiveL1.*` modules exceed 10 GB with 4 parallel jobs;
use `MemoryMax=16G` + swap and `LEAN_NUM_THREADS=2` (see `docs/BUILD_NOTES.md` §8).
