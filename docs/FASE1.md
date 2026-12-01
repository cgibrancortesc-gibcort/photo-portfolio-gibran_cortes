# Fase 1: puesta en marcha

Requisitos: Node 24, Python 3.10 o superior, cuenta de GitHub y cuenta de Cloudflare.
No necesitas dominio propio: el sitio usa una dirección `workers.dev`.

## 1. Copiar los archivos
Descomprime el ZIP en la raíz de tu repo, en tu rama de trabajo.
Si ya tienes `.gitignore`, combina ambos en lugar de reemplazarlo.

## 2. Probar en tu equipo
    npm install
    npm run dev          # http://localhost:4321
    npm run build

`npm install` crea `package-lock.json`. **Súbelo al repo**: el pipeline usa `npm ci`.

## 3. Agregar fotos
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python scripts/preparar_fotos.py originales/danza danza --autor "Tu Nombre"
    python scripts/check_fotos.py

Repite con `retrato` y `comercial-alimentos`. Nombra las originales de forma
descriptiva: el nombre se usa como texto alternativo.
Si el repo es público, las fotos también se pueden descargar desde GitHub.
Publica solo fotos para las que tengas autorización.
El script baja la calidad por pasos para no pasar de 1.5 MB; revisa el resultado.

## 4. Primer despliegue (manual, una sola vez)
Las vistas previas requieren que el Worker ya exista. Revisa antes el nombre en
`wrangler.jsonc` y tu nombre en `src/data/sitio.ts`.

    npx wrangler login
    npm run build
    npx wrangler deploy

Wrangler te mostrará la URL pública.

## 5. Configurar GitHub
En Cloudflare, crea un token de API con la plantilla **Edit Cloudflare Workers**,
limitado a tu cuenta. En GitHub: Settings > Secrets and variables > Actions.

| Tipo     | Nombre                  | Valor                     |
|----------|-------------------------|---------------------------|
| Secret   | `CLOUDFLARE_API_TOKEN`  | el token                  |
| Secret   | `CLOUDFLARE_ACCOUNT_ID` | ID de tu cuenta           |
| Variable | `SITE_URL`              | URL pública del paso 4    |

Nunca guardes el token en el repo.

## 6. Primer pull request
Abre un PR de tu rama hacia `main` (si tu rama principal tiene otro nombre,
cámbialo en el workflow). La URL de vista previa aparece en el log del paso
"Publicar vista previa". Al hacer merge se despliega a producción.

## 7. Simulacro de rollback
Hazlo antes de confiar en él. En una rama, agrega a `RUTAS` en
`scripts/smoke_test.py` una ruta inexistente con código 200, por ejemplo
`"/simulacro/": 200`, y haz merge. Resultado esperado: despliega, falla el
smoke test y restaura la versión previa. Comprueba el ID con
`npx wrangler deployments status`. Después revierte el cambio y documenta lo
ocurrido: es tu primer postmortem.

Nota: tras un rollback, `main` sigue conteniendo el cambio defectuoso.
Corrígelo o reviértelo con un nuevo PR.

Lecciones del primer simulacro (30 nov 2026):
- **Anota antes** el ID de la versión activa (`npx wrangler deployments status`)
  para comprobar después que el rollback volvió a esa misma versión.
- **El PR del simulacro saldrá en verde:** en PR no corre el smoke test.
- **El run de `main` debe terminar en rojo**, con "Rollback" en verde.
- **Revierte de inmediato** con `git revert -m 1 <commit del merge>` en una
  rama nueva. No integres nada más entre el simulacro y el revert: mientras la
  ruta falsa siga en `main`, todo merge se despliega y se revierte solo.
- **Repite el simulacro** tras cambios grandes al pipeline.

Cierre del simulacro (segundo simulacro, 30 nov 2026). No lo des por terminado
hasta comprobar las tres cosas:

    gh pr list --state all --limit 2          # el PR del revert dice MERGED, no CLOSED
    git fetch && git show origin/main:scripts/smoke_test.py | grep -c simulacro   # debe dar 0
    gh run list --branch main --limit 1       # el run del revert está en verde

El PR del revert puede cerrarse sin merge si se borra su rama antes de
integrarla. Desde el 30 nov 2026 el repo borra las ramas solo después del merge.

Postmortems: primer simulacro ([español](postmortems/2026-11-30-simulacro-rollback.md) ·
[inglés](postmortems/2026-11-30-rollback-drill.en.md)), segundo simulacro
([español](postmortems/2026-11-30-simulacro-rollback-2.md) ·
[inglés](postmortems/2026-11-30-rollback-drill-2.en.md)).
