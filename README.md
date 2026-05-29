# Chatbot RRHH — WhatsApp + Ollama + Portal Admin

Chatbot de Recursos Humanos para Dominican Watchman National. Opera por
WhatsApp, usa un LLM local (Mistral via Ollama) para entender mensajes y
ejecutar acciones, y expone un portal administrativo web.

## Stack

| Capa | Tecnología |
|------|-----------|
| Backend | FastAPI 0.115 · Python 3.11 · SQLAlchemy 2.0 async |
| Bases de datos | PostgreSQL 16 (sesiones/solicitudes) + SQL Server (lectura empleados) |
| LLM | Ollama (modelo Mistral) — corre en Kubernetes |
| WhatsApp | Meta Cloud API |
| Frontend | Next.js 14 · React 18 · TypeScript · Tailwind · shadcn/ui · TanStack Query |
| Auth | JWT en cookie httpOnly · SameSite=Strict · 8h |
| Real-time | Server-Sent Events (sesiones + conversaciones en vivo) |
| Tests | pytest (41 tests pasando) |

---

## Quickstart con Docker

**Requisitos**: Docker + Docker Compose v2.

### 1. Configurar variables de entorno

```bash
cp backend/.env.example backend/.env
```

Editá `backend/.env` y completá al menos:

- `JWT_SECRET_KEY` — generá con `openssl rand -hex 32`
- `OLLAMA_URL` — apuntá al Ollama (ej: `http://host.docker.internal:11434` o
  la URL de K8s vía `kubectl port-forward`)
- `WHATSAPP_*` — credenciales de Meta Cloud API
- `SQLSERVER_*` — credenciales del SQL Server externo

Los valores placeholder permiten que la app arranque, pero los flujos que
toquen esos servicios fallarán hasta que pongas valores reales.

### 2. Levantar todo

```bash
docker compose up --build
```

Esto arranca:

- **postgres** en `localhost:5432`
- **backend** en `localhost:8000` (aplica migraciones automáticamente al iniciar)
- **frontend** en `localhost:3000` (sirve UI y proxea `/api/*` al backend para
  mismo-origen — la cookie httpOnly funciona sin trucos)

Abrí **http://localhost:3000** en el browser.

### 3. Crear un admin

Con el stack corriendo, en otra terminal:

```bash
docker compose run --rm backend python -m scripts.create_admin \
    rafael@dwn.com.do "Rafael Castillo" mipassword123 admin
```

Ahora podés loguearte en el portal con esas credenciales.

### 4. (Opcional) Ollama en Kubernetes

Si Ollama corre en un cluster K8s, exponé el puerto al host:

```bash
kubectl port-forward svc/ollama 11434:11434
```

Y poné en `backend/.env`:

```
OLLAMA_URL=http://host.docker.internal:11434   # macOS / Windows
OLLAMA_URL=http://172.17.0.1:11434              # Linux (IP del docker bridge)
```

---

## Comandos útiles

```bash
# Ver logs del backend
docker compose logs -f backend

# Ver logs del frontend
docker compose logs -f frontend

# Correr tests del backend
docker compose run --rm backend pytest

# Aplicar nueva migración después de cambiar un modelo
docker compose run --rm backend alembic revision --autogenerate -m "descripcion"
docker compose run --rm backend alembic upgrade head

# Crear un viewer (sin permisos de escritura)
docker compose run --rm backend python -m scripts.create_admin \
    auditor@dwn.com.do "Auditor RRHH" pass1234 viewer

# Tirar todo y empezar limpio (BORRA la base de datos)
docker compose down -v
```

---

## Estructura del proyecto

```
backend/                FastAPI app
  app/
    config.py           Variables de entorno (pydantic-settings)
    core/               Logging, security (JWT/bcrypt), CSRF, roles
    db/                 Engines: postgres (async) + sqlserver (sync wrapped)
    models/             ORM SQLAlchemy 2.0 (sesiones, solicitudes, etc.)
    schemas/            Pydantic v2 (request/response, enriched)
    services/           Lógica: auth FSM, Ollama client, accion_executor,
                        WhatsApp client, PDF service, event_bus
    prompts/            System prompt de RHRobot
    routers/            REST + SSE (webhook, admin/*)
  alembic/              Migraciones PostgreSQL
  tests/                41 tests pytest
  scripts/              create_admin.py
  Dockerfile            Python 3.11 + ODBC Driver 18

frontend/               Next.js 14 App Router
  app/
    (auth)/login/       Página de login
    (dashboard)/        Layout + dashboard, solicitudes, sesiones, conversaciones
  components/
    auth/               LoginForm, ProtectedRoute
    layout/             Sidebar, Header, MobileNav
    dashboard/          KPIs, charts, sucursales
    solicitudes/        Tabla, filtros, detalle, PDF, estado
    sesiones/           Tabla en vivo, stats, revoke dialog
    conversaciones/     Búsqueda, chat panel, bubbles
    ui/                 shadcn primitives (button, dialog, badge, sheet…)
  lib/
    api/                Cliente axios + hooks de TanStack Query
    auth/               AuthContext (httpOnly cookies, sin localStorage)
    hooks/              useEventStream (SSE genérico)
    utils/              cn, format dates/phones/cedulas
  Dockerfile            Multi-stage Next standalone

k8s/                    Manifests de Kubernetes (skeleton)
docker-compose.yml      Stack dev completo
```

---

## Endpoints del backend

```
GET    /health                                          Healthcheck K8s
GET    /api/v1/webhook                                  Verificación Meta
POST   /api/v1/webhook                                  Recibe mensajes WhatsApp

POST   /api/v1/admin/login                              Login → setea cookie
GET    /api/v1/admin/me                                 Datos del admin actual
POST   /api/v1/admin/logout                             Borra cookie

GET    /api/v1/admin/dashboard                          KPIs + agregaciones

GET    /api/v1/admin/sesiones                           Lista enriquecida + stats
DELETE /api/v1/admin/sesiones/{telefono}                Revoca (admin)
GET    /api/v1/admin/sesiones/stream                    SSE: cambios en vivo

GET    /api/v1/admin/solicitudes                        Lista paginada + counts
GET    /api/v1/admin/solicitudes/{id}                   Detalle + empleado
PUT    /api/v1/admin/solicitudes/{id}/estado            Cambia estado (admin)
POST   /api/v1/admin/solicitudes/{id}/pdf               Sube PDF (admin)
DELETE /api/v1/admin/solicitudes/{id}/pdf               Elimina PDF (admin)
GET    /api/v1/admin/solicitudes/{id}/pdf               Sirve PDF (preview)
POST   /api/v1/admin/solicitudes/{id}/enviar-pdf        Envía por WhatsApp (admin)

GET    /api/v1/admin/conversaciones/{cedula}            Historial + empleado
GET    /api/v1/admin/conversaciones/{cedula}/stream     SSE: nuevos mensajes
```

Docs interactivas (solo en dev): **http://localhost:8000/docs**

---

## Seguridad

- **JWT en cookie httpOnly** — el frontend nunca ve el token; JavaScript no
  puede leerlo. Mitiga XSS robando credenciales.
- **SameSite=Strict** — la cookie no viaja en navegaciones cross-site,
  mitigando CSRF a nivel de browser.
- **Origin validation** — middleware `OriginValidationMiddleware` bloquea
  POST/PUT/DELETE/PATCH a `/api/v1/admin/*` sin header Origin válido. El
  webhook está exento porque Meta no envía Origin.
- **Comparación de tiempo constante en login** — siempre se llama
  `verify_password` aunque el usuario no exista, anti-timing attack.
- **Roles `admin` vs `viewer`** — viewers no pueden mutar nada; el frontend
  oculta acciones y el backend valida con `require_role`.
- **Aislamiento por cédula** — `ejecutar_accion` SIEMPRE usa la cédula de
  la sesión autenticada, nunca acepta cédulas que vengan del LLM
  (anti-prompt-injection).

---

## SSE en producción

El bus de eventos es in-memory (single replica). Para K8s multi-replica:

1. Reemplazar `app/services/event_bus.py` por un wrapper de Redis pub/sub.
2. Mantener la misma API pública (`bus.publish`, `bus.subscribe`).
3. Asegurar `proxy_buffering off` en el Ingress para SSE.

---

## Tests

```bash
docker compose run --rm backend pytest        # 41 tests
docker compose run --rm backend pytest -v     # verbose
```

Cubre:
- Parser JSON de Ollama (válido / inválido / texto con JSON embebido)
- FSM de autenticación (3 pasos + reset defensivo + credenciales malas)
- Aislamiento por cédula (consultar_bd respeta la cédula de sesión)
- Seguridad (JWT crear/decodificar/expirar/firma inválida, bcrypt)
# bot
#   b o t  
 #   b o t  
 