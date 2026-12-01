#!/usr/bin/env python3
"""Comprueba que el sitio publicado responde y sirve el commit esperado.

Distingue dos tipos de falla (postmortem del 30 nov 2026):
- Errores reales (HTTP inesperado o sin respuesta): falla si se repiten en
  --errores intentos seguidos.
- Propagación (la ruta aún sirve el commit anterior): se tolera hasta --limite
  segundos, mientras la versión nueva llega a todos los servidores.

Uso: python scripts/smoke_test.py https://mi-sitio.workers.dev --sha <commit>
     python scripts/smoke_test.py http://localhost:8787 --limite 0   # un solo intento
"""
import argparse
import sys
import time
import urllib.error
import urllib.request

RUTAS = {
    "/": 200,
    "/danza/": 200,
    "/retrato/": 200,
    "/comercial-alimentos/": 200,
    "/contacto/": 200,
    "/simulacro/": 200,  # SIMULACRO 2: ruta inexistente a propósito; quitar al terminar
    "/no-existe-smoke-test/": 404,
}


def pedir(url: str) -> tuple[int, str]:
    solicitud = urllib.request.Request(
        url, headers={"User-Agent": "smoke-test/1.0", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(solicitud, timeout=10) as respuesta:
            return respuesta.status, respuesta.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, ""


def revisar(base: str, sha: str) -> tuple[list[str], list[str]]:
    """Devuelve (errores reales, rutas que aún no sirven el commit)."""
    reales, propagacion = [], []
    for ruta, esperado in RUTAS.items():
        try:
            estado, cuerpo = pedir(base + ruta)
        except OSError as error:
            reales.append(f"{ruta}: sin respuesta ({error})")
            continue
        if estado != esperado:
            reales.append(f"{ruta}: HTTP {estado}, esperaba {esperado}")
        elif sha and estado == 200 and f'content="{sha}"' not in cuerpo:
            propagacion.append(f"{ruta}: todavía no sirve el commit {sha[:7]}")
    return reales, propagacion


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url")
    parser.add_argument("--sha", default="", help="commit que debe servir el sitio")
    parser.add_argument("--espera", type=float, default=10,
                        help="segundos entre intentos (10)")
    parser.add_argument("--errores", type=int, default=3,
                        help="intentos seguidos con error real antes de fallar (3)")
    parser.add_argument("--limite", type=float, default=120,
                        help="segundos máximos para que termine la propagación (120)")
    args = parser.parse_args()
    if not args.url.startswith(("http://", "https://")):
        print(f"URL inválida: '{args.url}'", file=sys.stderr)
        return 2

    inicio = time.monotonic()
    intento = 0
    seguidos = 0  # intentos consecutivos con error real
    while True:
        intento += 1
        reales, propagacion = revisar(args.url.rstrip("/"), args.sha)
        transcurrido = time.monotonic() - inicio
        if not reales and not propagacion:
            print(f"Smoke test OK en {transcurrido:.0f} s ({intento} intento(s))")
            return 0

        print(f"Intento {intento} ({transcurrido:.0f} s):", *reales, *propagacion, sep="\n  ")
        seguidos = seguidos + 1 if reales else 0
        if reales and seguidos >= args.errores:
            print(f"FALLA: errores reales en {seguidos} intento(s) seguido(s)")
            return 1
        if transcurrido + args.espera > args.limite:
            motivo = "errores reales" if reales else "la versión nueva no terminó de propagar"
            print(f"FALLA: {motivo} al llegar al límite de {args.limite:.0f} s")
            return 1
        time.sleep(args.espera)


if __name__ == "__main__":
    sys.exit(main())
