# Postmortem: segundo simulacro de rollback

[English version](2026-11-30-rollback-drill-2.en.md) ·
[Primer simulacro](2026-11-30-simulacro-rollback.md)

| | |
|---|---|
| **Fecha** | 30 nov 2026 (hora local UTC−6) |
| **Tipo** | Simulacro planeado (falla inducida a propósito) |
| **Severidad** | Ninguna: sin impacto para usuarios |
| **Estado** | Cerrado |
| **Formato** | Sin culpables (*blameless*) |

## Resumen

Tras aplicar las acciones del [primer simulacro](2026-11-30-simulacro-rollback.md),
se repitió la prueba para medir el efecto. La lógica del smoke test había
cambiado (PR #12): ahora distingue errores reales (falla en 3 intentos
seguidos) de propagación (espera hasta 120 s). **El rollback llegó en 28 s,
contra 58 s del primer simulacro.** Durante el cierre, el PR del revert se
cerró sin merge por error, y `main` mantuvo la ruta falsa unos minutos más; no
afectó a usuarios.

## Hipótesis

> Con la lógica nueva, una falla real se detecta en ~23 s (3 intentos con 10 s
> de espera) y el rollback sigue funcionando.

**Resultado: confirmada.** Detección en 24 s.

## Cambios desde el primer simulacro

| PR | Cambio | Acción del primer postmortem |
|---|---|---|
| #11 | Smoke test sin búfer (`python -u`) | 1 |
| #11 | `wrangler deploy --message` con el SHA | 2 |
| #11 | Lecciones del simulacro en `docs/FASE1.md` | 4 |
| #12 | Smoke test con dos presupuestos: 3 errores reales seguidos / 120 s de propagación | Hallazgo posterior: riesgo de rollback falso |

## Impacto

- **Usuarios:** ninguno. Igual que en el primer simulacro, solo cambió
  `scripts/smoke_test.py`.
- **Versión defectuosa activa:** 28 s (`6e1e1d72`).
- **`main` con la ruta falsa:** 19 min 20 s (23:08:33 → 23:21:53), unos 6 min
  más de lo necesario por el PR del revert cerrado sin merge.

## Estado de partida

| | |
|---|---|
| Commit en producción | `3e028cd` |
| Versión activa | `9f1894ad-0858-401b-9b9e-63c91e18bf13` (100%) |
| Smoke test contra producción | OK en 1 s |

## Cronología

| Hora local (UTC−6) | UTC | Evento |
|---|---|---|
| 23:07:42 | 05:07:42 | Se abre el PR #13 con la ruta `/simulacro/` |
| 23:07:46 | 05:07:46 | Run del PR: en verde (en PR no corre el smoke test) |
| 23:08:33 | 05:08:33 | Merge del PR #13 en `main` (`2f2dced`) |
| 23:08:36 | 05:08:36 | Arranca el run 46580791190 |
| 23:09:04 | 05:09:04 | "Anotar versión" guarda `9f1894ad` |
| 23:09:12 | 05:09:12 | Se despliega `6e1e1d72` ("Despliegue de main 2f2dced…") |
| 23:09:15 | 05:09:15 | Intento 1 (2 s): `/simulacro/: HTTP 404, esperaba 200` |
| 23:09:26 | 05:09:26 | Intento 2 (12 s): igual |
| 23:09:36 | 05:09:36 | Intento 3 (23 s): `FALLA: errores reales en 3 intento(s) seguido(s)` |
| 23:09:40 | 05:09:40 | El rollback restaura `9f1894ad` al 100% |
| 23:09:42 | 05:09:42 | El run termina en rojo (esperado); llega el correo de GitHub |
| 23:14:48 | 05:14:48 | Se abre el PR #14 con el revert |
| 23:15:51 | 05:15:51 | **El PR #14 se cierra sin merge** al borrarse su rama |
| 23:20:50 | 05:20:50 | Se restaura la rama |
| 23:20:58 | 05:20:58 | Se reabre el PR #14 |
| 23:21:53 | 05:21:53 | Merge del PR #14 (`4d060eb`) |
| 23:22:38 | 05:22:38 | Se despliega `a6225f36` |
| 23:22:39 | 05:22:39 | Intento 1: `/` y `/danza/` aún sirven el commit anterior |
| 23:22:50 | 05:22:50 | `Smoke test OK en 11 s (2 intento(s))`; run en verde |

## Métricas: antes y después

| Métrica | Simulacro 1 | Simulacro 2 | Cambio |
|---|---|---|---|
| Tiempo de detección | 55 s | **24 s** | −56% |
| Tiempo de recuperación (MTTR) | 58 s | **28 s** | −52% |
| Merge → recuperación | 95 s | **67 s** | −29% |
| Intentos hasta fallar | 6 | 3 | |
| Salida del smoke test en vivo | No | **Sí** | |
| Commit visible en cada versión de Cloudflare | No | **Sí** | |
| Merge defectuoso → corrección en `main` | ~18 min | ~19 min | Ver hallazgo 1 |

La detección restante (24 s) es casi toda espera deliberada: 3 intentos con
10 s entre cada uno, para no confundir un error aislado de red con una falla.

## Qué salió bien

1. **El rollback funcionó otra vez**, al ID correcto, en 4 segundos.
2. **La detección bajó a menos de la mitad** sin perder tolerancia: un error
   aislado no provoca rollback, porque se piden 3 intentos seguidos.
3. **El log mostró cada intento en vivo**, con su hora y los segundos
   transcurridos (acción 1).
4. **Cloudflare registró qué commit publicó cada versión**, incluida la
   defectuosa (acción 2). Antes solo el rollback tenía mensaje.
5. **La tolerancia a la propagación se probó en un caso real:** en el
   despliegue del revert, dos rutas tardaron en recibir la versión nueva; el
   smoke test lo trató como propagación y pasó en 11 s, sin rollback falso.

## Qué no salió bien

1. **El PR del revert se cerró sin merge.** Se borró su rama antes de
   integrarla, y GitHub cierra un PR cuando desaparece su rama. Nada lo
   impidió ni avisó de forma visible: el pipeline no corre al cerrar un PR.
   `main` siguió con la ruta falsa unos 6 minutos más. Si en ese lapso se
   hubiera integrado otro cambio, se habría desplegado y revertido solo.
2. **La corrección en `main` sigue siendo manual y lenta** (~19 min) frente a
   la recuperación automática (28 s). Es esperado en un simulacro, pero
   conviene una verificación explícita de cierre.

## Acciones

| # | Acción | Prioridad | Estado |
|---|---|---|---|
| 1 | Proteger `main` con una regla de rama: cambios solo por PR y con el check `sitio` en verde | Media | Hecha (30 nov 2026) |
| 2 | Agregar a `docs/FASE1.md` una verificación de cierre: el revert está en `main` (`git show origin/main:scripts/smoke_test.py` sin `/simulacro/`) y su run está en verde | Baja | Hecha (PR de `docs/proteger-main`) |
| 3 | Valorar bajar la espera entre intentos a 5 s (detección ~12 s) a cambio de más peticiones | Baja | Pendiente |
| 4 | Pendiente del primer postmortem: smoke test contra la vista previa (fase 3); `gh` ya actualizado | — | Pendiente |

## Lecciones

- **Medir antes y después convierte una mejora en evidencia.** El ciclo
  simulacro → postmortem → acciones → simulacro mostró un MTTR 52% menor.
- **Separar los tipos de falla** permitió detectar más rápido y, a la vez,
  tolerar más la propagación. No hubo que escoger entre las dos.
- **El cierre también es parte del procedimiento.** El rollback fue
  automático; el revert dependió de pasos manuales, y ahí apareció el error.

## Evidencia

- PR del simulacro: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/pull/13
- Run con rollback: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/actions/runs/46580791190
- PR del revert: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/pull/14
- Run tras el revert: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/actions/runs/46582410232
- Versiones de Cloudflare: `9f1894ad` (restaurada), `6e1e1d72` (defectuosa),
  `a6225f36` (tras el revert)
