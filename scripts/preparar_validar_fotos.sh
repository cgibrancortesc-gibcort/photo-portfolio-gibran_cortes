#!/usr/bin/env bash
# Prepara las fotos de todas las secciones y después las valida.
# Se detiene en la primera falla y termina con código distinto de 0.
#
# Uso:  ./scripts/preparar_validar_fotos.sh
#       AUTOR="Otro Nombre" ./scripts/preparar_validar_fotos.sh
# Requiere las originales en originales/<sección>/.
set -euo pipefail

# Si un comando falla, avisa en qué paso se detuvo.
paso="inicio"
trap 'echo "ERROR: se detuvo en el paso \"$paso\"" >&2' ERR

# Trabaja desde la raíz del repo, sin importar desde dónde se llame.
cd "$(dirname "$0")/.."

PY=.venv/bin/python
if [[ ! -x "$PY" ]]; then
  echo "ERROR: no existe .venv. Créalo con:" >&2
  echo "  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi

AUTOR="${AUTOR:-Gibran Cortes}"

# Las secciones salen de preparar_fotos.py: una sola lista que mantener.
paso="leer secciones"
lista=$("$PY" -c 'import sys; sys.path.insert(0, "scripts"); from preparar_fotos import SECCIONES; print(*SECCIONES, sep="\n")')
mapfile -t SECCIONES <<< "$lista"

for seccion in "${SECCIONES[@]}"; do
  paso="preparar $seccion"
  if [[ ! -d "originales/$seccion" ]]; then
    echo "ERROR: no existe originales/$seccion" >&2
    exit 1
  fi
  echo "== $seccion"
  "$PY" scripts/preparar_fotos.py "originales/$seccion" "$seccion" --autor "$AUTOR"
done

paso="validación"
echo "== Validación"
"$PY" scripts/check_fotos.py

echo "Todo listo"
