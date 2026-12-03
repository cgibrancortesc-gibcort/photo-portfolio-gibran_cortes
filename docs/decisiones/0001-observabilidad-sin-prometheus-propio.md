# ADR 0001: observabilidad sin un servidor de Prometheus propio

| | |
|---|---|
| **Estado** | Aceptada |
| **Fecha** | 2 dic 2026 |
| **Fase** | [2: observabilidad](../FASES.md#fase-2-observabilidad) |

## Contexto

La fase 2 necesita medir disponibilidad y latencia del sitio, mostrarlas en un
panel y alertar cuando fallen. Se consideró usar Prometheus y Grafana.

Prometheus funciona **consultando periódicamente** (*pull*) a procesos que
exponen sus métricas en una URL. Este proyecto no tiene ninguno:

- El sitio es estático y lo sirve la red de Cloudflare. No hay un servidor
  propio que exponga métricas.
- La única forma de usar Prometheus aquí sería montar un servidor aparte con un
  componente de sondas (*blackbox exporter*) que visite el sitio. Ese servidor
  tendría que estar encendido siempre.

## Alternativas

| Opción | A favor | En contra |
|---|---|---|
| Prometheus propio + blackbox exporter en un equipo o VM | Control total; aprendizaje de la operación de Prometheus | Hay que mantenerlo, actualizarlo y monitorearlo; si el equipo se apaga, el monitoreo se cae sin aviso; las sondas salen de una sola ubicación; costo de una VM 24/7 |
| **Grafana Cloud: monitoreo sintético, panel y alertas** | Sondas desde varias ubicaciones; sin servidor que mantener; almacena métricas en formato Prometheus y se consultan con PromQL; tiene plan gratuito | Dependencia de un proveedor y de los límites de su plan gratuito |
| Solo las analíticas de Cloudflare | Ya existen, sin configurar nada | No miden desde fuera; sin SLOs ni alertas a medida |

## Decisión

Usar **Grafana Cloud** con monitoreo sintético, panel y alertas, y sumar las
métricas de Cloudflare y de GitHub Actions. **No montar un servidor de
Prometheus propio.**

El alcance del proyecto (un sitio estático personal) no justifica operar un
servidor de métricas. Ese servidor sería un componente más que puede fallar,
y monitorearlo requeriría otro monitoreo. En SRE, cada componente que se agrega
debe pagar su costo de operación con valor; aquí no lo paga.

## Consecuencias

- **Positivas:** monitoreo continuo sin infraestructura propia; sondas desde
  varias regiones, como las de un visitante real; se aprende PromQL, que es lo
  que se reutiliza en cualquier stack con Prometheus.
- **Negativas:** no se practica la operación de un servidor de Prometheus;
  dependencia de Grafana Cloud y de los límites de su plan gratuito, que hay que
  revisar al configurar.
- **Cuándo revisar esta decisión:** si el proyecto llega a tener un servicio
  propio que exponga métricas, o si los límites del plan gratuito dejan de
  alcanzar.
