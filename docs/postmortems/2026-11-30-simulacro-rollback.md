# Postmortem: simulacro de rollback automático

[English version](2026-11-30-rollback-drill.en.md) ·
[Segundo simulacro](2026-11-30-simulacro-rollback-2.md)

| | |
|---|---|
| **Fecha** | 30 nov 2026 (hora local UTC−6) |
| **Tipo** | Simulacro planeado (falla inducida a propósito) |
| **Severidad** | Ninguna: sin impacto para usuarios |
| **Estado** | Cerrado |
| **Formato** | Sin culpables (*blameless*): se analiza el sistema, no a las personas |

## Resumen

Para comprobar que el rollback automático del pipeline funciona, se agregó al
smoke test una ruta que no existe (`/simulacro/`, esperando HTTP 200). Al
integrar el cambio en `main`, el pipeline desplegó la versión nueva, el smoke
test falló y el paso de rollback restauró la versión anotada antes del
despliegue. **Producción volvió a la versión anterior 58 segundos después del
despliegue, sin intervención humana.** Después se revirtió el cambio en `main`
con un PR y el pipeline quedó en verde.

## Hipótesis

> Si un despliegue a `main` no pasa el smoke test, el pipeline restaura por sí
> solo la versión que estaba activa antes de desplegar.

Hasta este simulacro, el paso de rollback nunca se había ejecutado: siempre se
había omitido porque el smoke test pasaba. Un mecanismo de recuperación que no
se ha probado no da garantías.

**Resultado: hipótesis confirmada.**

## Impacto

- **Usuarios:** ninguno. El cambio solo tocaba `scripts/smoke_test.py`, que no
  forma parte del sitio; la versión "defectuosa" servía el mismo contenido.
- **Versión defectuosa activa:** 58 s (`c592991a`).
- **`main` con el cambio de simulacro:** ~18 min, entre el merge del PR #8 y el
  del PR #9. En ese lapso, cualquier otro merge habría desplegado y se habría
  revertido solo. No hubo otros merges.

## Contexto

- Sitio estático en Astro, servido por Cloudflare Workers (assets estáticos).
- Pipeline en GitHub Actions. En push a `main`:
  1. **Anotar versión en producción:** guarda el ID de la versión activa.
  2. **Desplegar** con `wrangler deploy`.
  3. **Smoke test** (`scripts/smoke_test.py`): revisa rutas y que el meta
     `version` coincida con el commit; hasta 6 intentos cada 10 s.
  4. **Rollback** a la versión anotada, solo si el smoke test falla.
- Se hace rollback a un ID concreto y no a "la versión anterior", porque la
  anterior podría ser una vista previa de un PR.

## Estado de partida

| | |
|---|---|
| Commit en producción | `c0fdd5b` |
| Versión activa | `58a4f63f-0cea-4d48-96a8-d7523e38d79c` (100%) |
| Último run de `main` | En verde |
| Smoke test contra producción | OK |

## Cronología

| Hora local (UTC−6) | UTC | Evento |
|---|---|---|
| 21:33:11 | 03:33:11 | Se abre el PR #8 con la ruta `/simulacro/` |
| 21:33:15 | 03:33:15 | Run del PR: **en verde** (en PR no corre el smoke test) |
| 21:34:11 | 03:34:11 | Merge del PR #8 en `main` (`95651b2`) |
| 21:34:14 | 03:34:14 | Arranca el run 46569486868 en `main` |
| 21:34:43 | 03:34:43 | "Anotar versión" guarda `58a4f63f` |
| 21:34:48 | 03:34:48 | Se despliega `c592991a` al 100% |
| 21:34:49 | 03:34:49 | Empieza el smoke test |
| 21:35:43 | 03:35:43 | El smoke test falla tras 6 intentos: `/simulacro/: HTTP 404, esperaba 200` |
| 21:35:46 | 03:35:46 | El rollback restaura `58a4f63f` al 100%, con el mensaje "Smoke test fallido en 95651b2…" |
| 21:35:49 | 03:35:49 | El run termina **en rojo** (esperado) |
| ~21:36 | ~03:36 | Llega el correo de GitHub "Run failed: CI/CD - main" |
| 21:52:21 | 03:52:21 | Merge del PR #9, que revierte el PR #8 (`98f11b0`) |
| 21:52:59 | 03:52:59 | Se despliega `24edcacc` al 100% |
| 21:53:01 | 03:53:01 | Smoke test OK al primer intento; rollback omitido; run **en verde** |

## Métricas

| Métrica | Valor | Medición |
|---|---|---|
| Tiempo de detección | **55 s** | Despliegue (21:34:48) → falla del smoke test (21:35:43) |
| Tiempo de recuperación (MTTR) | **58 s** | Despliegue (21:34:48) → rollback completado (21:35:46) |
| Merge → recuperación | 1 min 35 s | 21:34:11 → 21:35:46 |
| Recuperación → aviso | ~15 s | Correo de GitHub |
| Merge defectuoso → corrección en `main` | ~18 min | 21:34:11 → 21:52:21 |

Casi todo el tiempo de detección es espera deliberada: 6 intentos con 10 s
entre cada uno, pensados para tolerar la propagación de la versión nueva.

## Detección

El smoke test detectó la falla como se diseñó. La alerta llegó por el correo
automático de GitHub cuando el run terminó en rojo: nadie tuvo que estar
mirando el pipeline.

## Respuesta y recuperación

- **Automática:** el paso de rollback ejecutó
  `wrangler rollback 58a4f63f… --message "Smoke test fallido en 95651b2…"`.
  Wrangler hace dos preguntas (mensaje y confirmación), pero en un entorno no
  interactivo usó sus valores por defecto y continuó
  ("Using default value in non-interactive context").
- **Manual:** se revirtió el cambio en `main` con `git revert -m 1` en un PR
  aparte (PR #9). El rollback detiene el daño en producción, pero el código
  defectuoso sigue en `main` hasta que se corrige.

## Verificación posterior

- `wrangler deployments status` mostró `58a4f63f` al 100% con el mensaje del
  rollback.
- Producción servía `c0fdd5b` (meta `version`) y pasaba el smoke test de esa
  versión.
- Tras el PR #9: versión `24edcacc` al 100%, producción sirviendo `98f11b0`,
  smoke test OK.

## Qué salió bien

1. **El rollback funcionó a la primera**, al ID correcto y en 3 segundos.
2. **La anotación previa de la versión funcionó:** el ID guardado antes de
   desplegar fue exactamente el que se restauró.
3. **Wrangler no se quedó esperando confirmación en CI**, que era el riesgo
   principal del simulacro.
4. **La alerta llegó sola** por correo.
5. **El mensaje del rollback** deja rastro en Cloudflare de por qué ocurrió y
   qué commit lo causó.

## Qué no salió bien o sorprendió

1. **El PR salió en verde.** La vista previa no corre el smoke test, así que
   este tipo de falla solo se detecta después de desplegar a producción.
2. **La salida del smoke test no se ve en vivo.** Los 6 intentos aparecen en el
   log con la misma hora (21:35:43): Python acumula la salida cuando no escribe
   en una terminal y la imprime al terminar. Durante casi un minuto el log no
   mostró nada.
3. **Los despliegues no indican qué commit publicaron.**
   `wrangler deployments list` muestra `Source: Unknown` y sin mensaje; solo el
   rollback tiene uno.
4. **`main` queda con el código defectuoso después del rollback.** Es el
   comportamiento esperado, pero exige revertir pronto: mientras tanto, todo
   merge se despliega y se revierte solo.
5. **`gh run watch` siguió corriendo** después de que el run terminó
   (gh 2.46). No es parte del sistema, pero confunde al seguir el simulacro.

## Acciones

| # | Acción | Prioridad | Estado |
|---|---|---|---|
| 1 | Correr el smoke test sin búfer (`python -u` en el workflow o `flush=True` en el script) para ver cada intento en vivo | Alta | Hecha (PR #11) |
| 2 | Agregar `--message` con el SHA del commit a `wrangler deploy`, para saber qué publicó cada despliegue | Media | Hecha (PR #11) |
| 3 | Correr el smoke test contra la vista previa en los PR, para detectar fallas antes del merge | Media | Pendiente (fase 3) |
| 4 | Documentar en `docs/FASE1.md` que el revert debe hacerse de inmediato y que no se integra nada entre el simulacro y el revert | Baja | Hecha (PR #11) |
| 5 | Repetir el simulacro tras cambios grandes al pipeline (por ejemplo, al separar CI y despliegue) | Baja | Hecha ([simulacro 2](2026-11-30-simulacro-rollback-2.md)) |
| 6 | Actualizar `gh` a una versión reciente | Baja | Hecha (30 nov 2026): gh 2.106.0 |

## Lecciones

- **Un rollback que no se ha probado no es un rollback.** Ahora hay evidencia
  de que funciona, con tiempos medidos.
- **El rollback y la corrección son pasos distintos:** el primero recupera el
  servicio en segundos; el segundo corrige el código y puede esperar unos
  minutos, pero no días.
- **Los tiempos medidos aquí** (detección 55 s, recuperación 58 s) son la línea
  base para definir SLOs en la fase 3.

## Evidencia

- PR del simulacro: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/pull/8
- Run con rollback: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/actions/runs/46569486868
- PR del revert: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/pull/9
- Run tras el revert: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/actions/runs/46571661662
- Versiones de Cloudflare: `58a4f63f` (restaurada), `c592991a` (defectuosa),
  `24edcacc` (tras el revert)
