#!/usr/bin/env bash
# setup_workspace.sh — подготовить рабочее пространство для сборки среза CFSG из исходников.
# Использование: bash scripts/setup_workspace.sh [ws-dir]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WS="${1:-$ROOT/ws}"
TOOLCHAIN="${TOOLCHAIN:-leanprover/lean4:v4.36.0}"
CFSG_REV="${CFSG_REV:-b78a4e29973b8eaa19bd9f951f597338d80ff356}"
MATHLIB_REV="${MATHLIB_REV:-fc4f59e577feb1a4956671bc04ac18aaaf8cd842}"
TAU_REV="${TAU_REV:-d91980bdc255e6e50506be147ad9bcb88eb9fcc0}"
mkdir -p "$WS/.lake/packages"
SPARSE_FILE="${SPARSE_FILE:-$ROOT/slices/five_transitive_sparse.txt}"
PACK="${PACK:-}"
cp "$ROOT/lakefile.toml" "$WS/lakefile.toml"
if [ -n "$PACK" ]; then
  # Slice.lean imports all target modules of the pack (one module per line in packs/<PACK>.txt).
  awk 'NF && $1 !~ /^#/ {print "import " $1}' "$ROOT/packs/$PACK.txt" > "$WS/Slice.lean"
else
  cp "$ROOT/Slice.lean" "$WS/Slice.lean"
fi
printf '%s\n' "$TOOLCHAIN" > "$WS/lean-toolchain"
# В манифесте лежат все пакеты конфигурации v4.36.0; Lake требует только реально нужные
# (cfsg, TauCeti, mathlib и их транзитивные зависимости).
cp "$ROOT/manifests/lake-manifest-v436.json" "$WS/lake-manifest.json"
fetch_shallow() { # url rev dir
  local url="$1" rev="$2" dir="$3"
  if [ ! -d "$dir/.git" ]; then
    mkdir -p "$dir"
    git -C "$dir" init -q
    git -C "$dir" remote add origin "$url"
    git -C "$dir" fetch -q --depth 1 origin "$rev"
    git -C "$dir" checkout -q FETCH_HEAD
  fi
}
fetch_shallow "https://github.com/leanprover-community/mathlib4.git" "$MATHLIB_REV" "$WS/.lake/packages/mathlib"
fetch_shallow "https://github.com/TauCetiProject/TauCeti" "$TAU_REV" "$WS/.lake/packages/TauCeti"
# CFSG: разреженный checkout только замыкания нужного среза (полный исходник 17 ГБ не влезает в раннер)
CFSG_DIR="$WS/.lake/packages/cfsg"
if [ ! -d "$CFSG_DIR/.git" ]; then
  mkdir -p "$CFSG_DIR"
  git -C "$CFSG_DIR" init -q
  git -C "$CFSG_DIR" remote add origin "https://github.com/AxiomMath/CFSG.git"
  git -C "$CFSG_DIR" sparse-checkout init --no-cone
  git -C "$CFSG_DIR" sparse-checkout set --no-cone --stdin < "$SPARSE_FILE"
  git -C "$CFSG_DIR" fetch -q --depth 1 --filter=blob:none origin "$CFSG_REV"
  git -C "$CFSG_DIR" checkout -q FETCH_HEAD
fi
echo "workspace ready: $WS"
