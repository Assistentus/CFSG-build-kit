#!/usr/bin/env bash
# make_port_ws.sh <task> <ws-dir> <pkgs-dir> <port-dir> <challenge-dir> <cfsg-root> <lake-manifest.json>
# <pkgs-dir> — .lake/packages готового воркспейса профиля v4.36.0; <port-dir> — наш порт
# (Submission.lean + Submission/); <challenge-dir> — generated/<task> (ChallengeDeps, Challenge); результат —
# `lake build Submission` в полученном каталоге, затем `lake env lean AxCheck.lean` (#print axioms).
# Локальный воркспейс проверки CFSG-порта: то же дерево, что на сервере (Submission, Challenge,
# ChallengeDeps, настоящий Comparator.Solution из CFSG), пакеты профиля v4.36.0 — симлинками.
set -euo pipefail
usage() { sed -n '2,/^set -euo/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'; }
case "${1:-}" in -h|--help) usage; exit 0;; "") usage >&2; exit 2;; esac
[ $# -eq 7 ] || { echo "нужно 7 аргументов, получено $#; см. --help" >&2; exit 2; }
T="$1" WS="$2" PK="$3" PORT="$4" CH="$5" CFSG="$6" MAN="$7"
[ -f "$MAN" ] || { echo "нет манифеста $MAN" >&2; exit 2; }
mkdir -p "$WS/.lake/packages" "$WS/Comparator"
for p in "$PK"/*; do l="$(basename "$p")"; [ -e "$WS/.lake/packages/$l" ] || ln -s "$(readlink -f "$p")" "$WS/.lake/packages/$l"; done
cat > "$WS/lakefile.toml" <<EOF
name = "port_$T"
defaultTargets = ["Submission"]
allowNonModules = true

[leanOptions]
autoImplicit = false

[[require]]
name = "cfsg"
git = "https://github.com/AxiomMath/CFSG.git"
rev = "b78a4e29973b8eaa19bd9f951f597338d80ff356"

[[require]]
name = "TauCeti"
git = "https://github.com/TauCetiProject/TauCeti.git"
rev = "d91980bdc255e6e50506be147ad9bcb88eb9fcc0"

[[require]]
name = "mathlib"
git = "https://github.com/leanprover-community/mathlib4.git"
rev = "fc4f59e577feb1a4956671bc04ac18aaaf8cd842"

[[lean_lib]]
name = "ChallengeDeps"

[[lean_lib]]
name = "Challenge"

[[lean_lib]]
name = "Comparator"

[[lean_lib]]
name = "Submission"
EOF
printf 'leanprover/lean4:v4.36.0\n' > "$WS/lean-toolchain"
cp "$MAN" "$WS/lake-manifest.json"
for f in ChallengeDeps.lean Challenge.lean WorkspaceTest.lean; do [ -f "$CH/$f" ] && cp "$CH/$f" "$WS/"; done
cp "$CFSG/Comparator/Challenge.lean" "$CFSG/Comparator/Solution.lean" "$WS/Comparator/"
cp "$PORT/Submission.lean" "$WS/"; rm -rf "$WS/Submission"; cp -r "$PORT/Submission" "$WS/Submission"
printf 'import Submission\n#print axioms Submission.%s\n' "$T" > "$WS/AxCheck.lean"
echo "workspace ready: $WS"
