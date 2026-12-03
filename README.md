# Portafolio fotográfico

Sitio de fotografía de danza, retrato y comercial de alimentos, con página de
contacto (WhatsApp, Instagram y correo), construido con Astro y preparado para
operarse con prácticas de SRE.

## Arquitectura
- **Astro:** sitio estático
- **Cloudflare Workers (assets estáticos):** hospedaje
- **GitHub Actions:** integración y despliegue continuos
- **Python y Pillow:** preparación y validación de fotografías

## Cómo se opera este sitio
1. Cada pull request hacia `main` valida las fotos y construye el sitio.
2. Si pasa y la rama pertenece a este repo, se publica una vista previa.
3. Al integrar en `main` se despliega a producción.
4. Un smoke test comprueba las rutas y que responda el commit recién desplegado.
5. Si el smoke test falla, se intenta restaurar la versión que estaba activa.

## Decisiones de diseño
- **Construir una vez:** se despliega lo construido en esa misma ejecución.
- **Concurrencia controlada:** no hay dos ejecuciones simultáneas sobre `main`.
- **Rollback a una versión concreta:** se anota su ID antes de desplegar, porque
  la versión inmediata anterior podría ser una vista previa.
- **Privacidad de las fotos:** el procesamiento elimina el GPS y el resto de los
  metadatos originales; el pipeline rechaza fotos con datos GPS.
- **Presupuesto de imagen:** máximo 2400 px por lado y 1.5 MB por foto.
- **Smoke test que distingue fallas:** un error HTTP repetido en 3 intentos
  seguidos (~20 s) provoca rollback; si una ruta aún sirve el commit anterior,
  se espera hasta 120 s a que la versión nueva llegue a todos los servidores.
  Así se evitan rollbacks falsos sin retrasar la detección de fallas reales.
- **`main` protegida:** solo se integra por PR, con el check `sitio` en verde y
  la rama al día con `main`; sin force push, sin borrado y sin excepciones. Las
  ramas se borran solas después del merge.
- **Datos de contacto en un solo lugar:** viven en `src/data/sitio.ts` y se
  validan al compilar; un dato mal escrito rompe el build, no el sitio publicado.
- **Íconos sin dependencias:** SVG en línea de Simple Icons (CC0), sin peticiones
  externas ni rastreadores.

## Uso local
    nvm use
    npm install
    npm run dev

La puesta en marcha completa y el simulacro de rollback están en
[docs/FASE1.md](docs/FASE1.md). Los postmortems están en
[docs/postmortems/](docs/postmortems/).

## Estado y siguientes pasos
- [x] Compilación verificada (local y en CI)
- [x] Primer despliegue (pipeline de `main` con smoke test en verde)
- [x] Simulacro de rollback (30 nov 2026: detección en 55 s, recuperación en
      58 s; postmortem en [español](docs/postmortems/2026-11-30-simulacro-rollback.md)
      y [inglés](docs/postmortems/2026-11-30-rollback-drill.en.md))
- [x] Segundo simulacro tras las mejoras (detección en 24 s, recuperación en
      28 s; postmortem en [español](docs/postmortems/2026-11-30-simulacro-rollback-2.md)
      y [inglés](docs/postmortems/2026-11-30-rollback-drill-2.en.md))

Plan completo por fases, con alcance y criterio de terminado: [docs/FASES.md](docs/FASES.md).

- [x] Fase 1: puesta en marcha (sitio, CI/CD, smoke test, rollback y simulacros)
- [ ] Fase 2: observabilidad (SLIs, SLOs, monitoreo sintético, alertas y métricas DORA)
- [ ] Fase 3: presentación (animaciones, "Sobre mí", "Videos")
- [ ] Fase 4: Terraform y replicabilidad
- [ ] Fase 5: entrega de fotos a clientes
- [ ] Fase 6: seguimiento por folio

Decisiones de arquitectura (ADR): [docs/decisiones/](docs/decisiones/).
