# Fases del proyecto

Plan por fases del portafolio. Cada fase tiene un tema central, un alcance
acotado y un criterio de "terminado" verificable. Se actualiza al avanzar; el
detalle de cada fase se escribe al empezarla (como `docs/FASE1.md`).

## Prácticas en todas las fases

- **Una rama corta y un PR por cambio**, con `main` protegida (check `sitio` en
  verde y rama al día).
- **Cierre con un gameday:** una falla simulada que pruebe lo construido en la
  fase, con su postmortem sin culpables en `docs/postmortems/` (español e
  inglés).
- **Decisiones importantes como ADR** en `docs/decisiones/`: contexto,
  alternativas, decisión y consecuencias.
- **Presupuesto de rendimiento:** desde la fase 2, ningún cambio publicado debe
  romperlo ni consumir el presupuesto de error del SLO.

## Resumen

| Fase | Tema | Estado |
|---|---|---|
| 1 | Puesta en marcha: sitio, CI/CD, smoke test y rollback | ✅ Completa (30 nov 2026) |
| 2 | Observabilidad | Siguiente |
| 3 | Presentación | Pendiente |
| 4 | Terraform y replicabilidad | Pendiente |
| 5 | Entrega de fotos a clientes | Pendiente |
| 6 | Seguimiento por folio | Pendiente |

El orden sigue las dependencias: primero se mide (2) para poder comprobar que
los cambios estéticos no empeoran el sitio (3); la infraestructura se vuelve
código (4) antes de crear infraestructura nueva para clientes (5 y 6).

---

## Fase 1: puesta en marcha ✅

Detalle en [FASE1.md](FASE1.md).

- Sitio estático en Astro sobre Cloudflare Workers, con CI/CD en GitHub Actions.
- Smoke test después de cada despliegue y rollback automático a una versión
  concreta.
- Dos simulacros de rollback con postmortem: recuperación de 58 s a 28 s.
- `main` protegida.

## Fase 2: observabilidad

**Objetivo:** saber, con datos y sin mirar a mano, si el sitio funciona para
quien lo visita, y enterarse primero cuando no.

**Alcance:**

1. **SLIs y SLOs** documentados:
   - Disponibilidad: porcentaje de sondas externas que reciben la respuesta
     esperada.
   - Latencia: percentil 95 del tiempo de respuesta de las sondas.
   - SLO inicial y **política de presupuesto de error** (qué se hace cuando se
     agota: por ejemplo, congelar cambios estéticos y priorizar confiabilidad).
     Los valores se ajustan tras las primeras semanas de datos.
2. **Monitoreo sintético continuo** en Grafana Cloud: sondas desde varias
   ubicaciones a las mismas rutas que revisa el smoke test.
3. **Panel** con disponibilidad, latencia y presupuesto de error restante.
4. **Alertas** por correo cuando el sitio no responde o el presupuesto de error
   se consume demasiado rápido.
5. **Métricas de Cloudflare** (peticiones, errores, caché) en el mismo panel.
6. **Métricas de entrega (DORA)** a partir de GitHub Actions: frecuencia de
   despliegue, tiempo de entrega de un cambio, tasa de cambios fallidos y tiempo
   de recuperación.
7. **Línea base de rendimiento** (Lighthouse): LCP, peso de la portada y
   puntaje, como presupuesto de rendimiento para la fase 3.
8. **Runbook** "el sitio no responde": qué revisar, en qué orden y cuándo hacer
   rollback manual.
9. **Gameday de caída:** confirmar que la alerta llega y medir cuánto tarda.
10. **Pendiente heredado:** decidir con datos si la espera entre intentos del
    smoke test baja de 10 s a 5 s (acción 3 del segundo postmortem).

**Fuera de alcance:** Prometheus propio (ver
[ADR 0001](decisiones/0001-observabilidad-sin-prometheus-propio.md)), logs
centralizados y trazas.

**Terminado cuando:**

- [ ] SLIs, SLOs y política de presupuesto de error escritos y versionados
- [ ] Monitoreo sintético activo sobre todas las rutas del smoke test
- [ ] Panel visible con disponibilidad, latencia, presupuesto de error, métricas
      de Cloudflare y métricas DORA
- [ ] Alerta probada en un gameday, con tiempo de aviso medido y postmortem
- [ ] Runbook escrito y usado en el gameday
- [ ] Línea base de rendimiento registrada

**Duración estimada:** 2 días.

**Depende de ti:** crear la cuenta de Grafana Cloud y guardar sus credenciales
fuera del repo (secretos de GitHub o variables locales).

**Punto a resolver al planearla:** el rollback automático recupera el sitio en
~28 s, así que una caída simulada puede terminar antes de que la alerta se
dispare. El gameday necesita una falla que dure más que el umbral de la alerta,
sin afectar a usuarios reales más de lo necesario.

## Fase 3: presentación

**Objetivo:** mejorar la estética del portafolio sin empeorar su velocidad ni
su accesibilidad.

**Alcance:**

1. **Animación de carga** de las imágenes: solo CSS, sin librerías; respeta la
   preferencia de reducir movimiento; no retrasa la carga.
2. **Botones de sección con imagen** representativa y el título debajo.
3. **Página "Sobre mí"** con texto de presentación (escrito por el fotógrafo) y
   una foto propia procesada como las demás.
4. **Página "Videos":** imágenes propias que enlazan a los reels de Instagram.
5. Cada página nueva entra en el smoke test y en el monitoreo sintético.
6. **Pendiente heredado:** smoke test contra la vista previa de cada PR, para
   detectar fallas antes del merge (acción 3 del primer postmortem).

**Fuera de alcance:** alojar videos en el sitio.

**Terminado cuando:**

- [ ] Los cuatro cambios publicados
- [ ] Rendimiento dentro del presupuesto de la fase 2, medido antes y después
- [ ] Sin consumo anómalo del presupuesto de error
- [ ] Smoke test corriendo contra la vista previa en los PR
- [ ] Gameday y postmortem

## Fase 4: Terraform y replicabilidad

**Objetivo:** que esta base pueda replicarse para otros sitios (por ejemplo, un
presskit de DJ o un servicio de reparación de cómputo) solo con código.

**Alcance:**

1. Infraestructura de Cloudflare como código.
2. Configuración de GitHub como código: secretos, variables, ruleset de `main` y
   borrado automático de ramas (hoy configurados a mano).
3. Estado de Terraform en un backend remoto, con secretos fuera del repo.
4. Plantilla reutilizable para crear un sitio nuevo con la misma base.
5. Dominio propio como variable opcional: sin dominio usa `workers.dev`.

**Terminado cuando:**

- [ ] La configuración actual se reproduce con Terraform sin pasos manuales
- [ ] Un sitio de prueba nuevo se crea desde la plantilla y pasa su smoke test
- [ ] Gameday y postmortem

## Fase 5: entrega de fotos a clientes

**Objetivo:** entregar galerías por un enlace propio en lugar de Google Drive.

**Alcance:**

1. Almacenamiento en Cloudflare R2, creado con Terraform. Decisión por escribir
   como ADR: sin costo por descarga, mismo proveedor que el sitio y API
   compatible con S3.
2. Enlaces temporales que caducan.
3. SLO propio del servicio de entrega.

**Antes de empezar:** comprar el dominio propio, para que los enlaces que ven
los clientes sean profesionales.

**Terminado cuando:**

- [ ] Un cliente de prueba descarga su galería con un enlace temporal
- [ ] El enlace deja de funcionar al caducar
- [ ] SLO y alerta del servicio de entrega activos
- [ ] Gameday y postmortem

## Fase 6: seguimiento por folio

**Objetivo:** que cada cliente vea el estado de su servicio y, al final, su
enlace de entrega.

**Alcance:**

1. Tablero de estado consultable con un folio o enlace único, imposible de
   adivinar (no secuencial).
2. Forma de actualizar el estado del servicio.
3. Aviso de privacidad para los datos de clientes.
4. Al terminar el servicio, el tablero muestra el enlace de la fase 5.

**Terminado cuando:**

- [ ] Un cliente de prueba consulta su estado y ve su enlace al final
- [ ] Un folio inventado no revela información
- [ ] Aviso de privacidad publicado
- [ ] Gameday y postmortem
