#!/usr/bin/env bash
# build_slice.sh — собрать целевой модуль CFSG из исходников (без опоры на чужой кэш CFSG).
# Использование: bash scripts/build_slice.sh [target-module] [ws-dir]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="${1:-CFSG.Permutation.FiveTransitive}"
WS="${2:-$ROOT/ws}"
export PATH="$HOME/.elan/bin:$PATH"
cd "$WS"
# 1) Кэш Mathlib (единственная зависимость, для которой публичный кэш обязателен).
if [ "${SKIP_MATHLIB_CACHE:-0}" != "1" ]; then
  timeout 3600 lake exe cache get || echo "mathlib cache get failed (продолжаем; Lake соберёт нужное из исходников)"
fi
# 2) Сборка CFSG-цели и её зависимостей (TauCeti и нужные модули Mathlib соберутся по мере надобности).
if [ "$TARGET" = "Slice" ]; then
  LEAN_NUM_THREADS="${LEAN_NUM_THREADS:-4}" lake build Slice 2>&1 | tee "$ROOT/build.log"
else
  LEAN_NUM_THREADS="${LEAN_NUM_THREADS:-4}" lake build "+$TARGET" 2>&1 | tee "$ROOT/build.log"
fi
