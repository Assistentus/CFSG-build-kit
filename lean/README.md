# lean/

Standalone Lean files that are **not part of any build** in this repository.

- `spread/SpreadDerivedAbelian.lean` — structural lemmas for finite groups whose nontrivial quotients
  are cyclic, written for the lean-eval task `annals_spread_of_a_finite_group` (profile Lean v4.36.0,
  mathlib `fc4f59e5`, `ChallengeDeps` of that task). It reduces the non-perfect case of the task's
  `WallB3` gap to elementary commutator algebra. It imports no CFSG module.
  It is kept here for reference only; to check it, drop it into that task's workspace and run
  `lake env lean spread/SpreadDerivedAbelian.lean`.
