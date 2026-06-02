# Despliegue QA — Chatbot RRHH

Guía paso a paso para desplegar el chatbot al cluster Kubernetes QA. Todos los manifests viven en `k8s/` y apuntan al namespace `chatbot-qa`.

## Estado actual

Cluster QA (`kubernetes-admin@cluster.local`). Publicado por HTTPS el 2026-05-26:

| Componente | URL / Servicio | Estado |
|---|---|---|
| Frontend | https://chatbotempleados.dwn.com.do | Running 2/2 — público, TLS válido |
| Backend API | https://api-chatbotempleados.dwn.com.do | Running 2/2 — público, TLS válido |
| Webhook WhatsApp (Twilio) | https://api-chatbotempleados.dwn.com.do/api/v1/webhook | Alcanzable por HTTPS público (falta configurar URL en Twilio) |
| Postgres | postgres-service:5432 (chatbot_dwn) | Migrado a head |
| Ollama | ollama-service:11434 (mistral) | 4.4 GB cargado |
| Admin inicial | admin@dwn.com.do / Chatbot2026! | Login OK |

**Registry**: Docker Hub `docker.io/ymonterom/chatbot-{backend,frontend}:qa` (repos públicos).
**Gateway**: compartido `gateway/nginx-gateway`. IP interna `172.16.130.206`; expuesto a internet en la IP pública `190.167.213.102` (NAT de infra) por :80 (redirige a :443) y :443.
**TLS**: certificados Let's Encrypt **prod** (`chatbot-frontend-tls`, `chatbot-backend-tls` en ns `gateway`), emitidos por cert-manager vía HTTP-01, renovación automática.

### Pendiente

- **SQL Server `qa_eikon_k8s`**: usuario `jgomez` da `Login failed 4060` desde el cluster. Validar con DBA que el user tenga `db_datareader` sobre `qa_eikon_k8s` y que el firewall del SQL Server (172.16.215.13:31433) acepte la IP de salida del cluster.
- **Webhook Twilio**: el endpoint ya está accesible por HTTPS público. Falta el paso manual en la consola de Twilio (ver §5): en el Sandbox de WhatsApp (o el sender de producción) poner "When a message comes in" → `https://api-chatbotempleados.dwn.com.do/api/v1/webhook` (POST). La firma se valida con `X-Twilio-Signature` (no hay verify token ni handshake como en Meta).

## 0. Pre-requisitos

- `kubectl` configurado contra el cluster QA (`kubectl config current-context`).
- Acceso al container registry (Docker Hub / GHCR / registry interno).
- `cert-manager` instalado en el cluster con `ClusterIssuer` `letsencrypt-staging`.
- `ingress-nginx` instalado.
- Un `StorageClass` por defecto (revisar con `kubectl get sc`). Si no se llama `standard`, ajustar `k8s/postgres/pvc.yaml` y `k8s/ollama/pvc.yaml`.
- DNS apuntando a la IP del Ingress:
  - `chatbotempleados.dwn.com.do` → frontend
  - `api-chatbotempleados.dwn.com.do` → backend (webhook de WhatsApp)
- SQL Server externo (`qa_eikon_k8s`) alcanzable desde el cluster con usuario read-only.

## 1. Build y push de imágenes

Definir el registry una vez:

```bash
export REGISTRY=ghcr.io/tuorg            # o el registry que uses
export TAG=qa-$(date +%Y%m%d-%H%M)
```

Backend:

```bash
docker build -t $REGISTRY/chatbot-backend:$TAG ./backend
docker tag  $REGISTRY/chatbot-backend:$TAG $REGISTRY/chatbot-backend:qa
docker push $REGISTRY/chatbot-backend:$TAG
docker push $REGISTRY/chatbot-backend:qa
```

Frontend (Next.js standalone, necesita `BACKEND_URL` en build time):

```bash
docker build \
  --build-arg BACKEND_URL=http://chatbot-backend-service \
  -t $REGISTRY/chatbot-frontend:$TAG \
  ./frontend
docker tag  $REGISTRY/chatbot-frontend:$TAG $REGISTRY/chatbot-frontend:qa
docker push $REGISTRY/chatbot-frontend:$TAG
docker push $REGISTRY/chatbot-frontend:qa
```

Sustituir `REGISTRY/` en los manifests por el valor real:

```bash
grep -rl 'REGISTRY/chatbot' k8s/ | xargs sed -i "s|REGISTRY/|$REGISTRY/|g"
```

## 2. Secrets

Copiar el template y completar con valores reales (base64):

```bash
cp k8s/secrets.yaml.example k8s/secrets.yaml
# Editar k8s/secrets.yaml con: echo -n "valor" | base64 -w0
```

Generar el JWT secret:

```bash
openssl rand -hex 32 | tr -d '\n' | base64 -w0
```

Recordá que `postgres-url` y `postgres-password` deben coincidir:
- `postgres-url`: `postgresql+asyncpg://chatbot:MIPASS@postgres-service:5432/chatbot_dwn`
- `postgres-password`: `MIPASS`

Verificá que `k8s/secrets.yaml` esté en `.gitignore`.

## 3. Aplicar manifests

```bash
# Namespace
kubectl apply -f k8s/namespace.yaml

# Config + Secrets
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secrets.yaml

# Postgres
kubectl apply -f k8s/postgres/
kubectl rollout status deploy/postgres -n chatbot-qa --timeout=180s

# Ollama (el postStart hace pull mistral, puede tardar 5-10 min la primera vez)
kubectl apply -f k8s/ollama/
kubectl rollout status deploy/ollama -n chatbot-qa --timeout=900s

# Migraciones (espera postgres, corre alembic upgrade head)
kubectl apply -f k8s/jobs/migrate.yaml
kubectl wait --for=condition=complete --timeout=180s job/chatbot-migrate -n chatbot-qa

# Seed del admin inicial (lee email/nombre/password del Secret)
kubectl apply -f k8s/jobs/seed-admin.yaml
kubectl wait --for=condition=complete --timeout=120s job/chatbot-seed-admin -n chatbot-qa

# Backend + frontend
kubectl apply -f k8s/backend/
kubectl apply -f k8s/frontend/
kubectl rollout status deploy/chatbot-backend  -n chatbot-qa --timeout=300s
kubectl rollout status deploy/chatbot-frontend -n chatbot-qa --timeout=300s
```

## 4. Validación post-deploy

```bash
# Pods sanos
kubectl get pods -n chatbot-qa

# Logs del backend
kubectl logs -n chatbot-qa deploy/chatbot-backend --tail=100

# Health desde dentro del cluster
kubectl run curl --rm -it --image=curlimages/curl -n chatbot-qa -- \
  curl -s http://chatbot-backend-service/health

# Modelo cargado en Ollama
kubectl exec -n chatbot-qa deploy/ollama -- ollama list

# DNS / TLS
curl -I https://chatbotempleados.dwn.com.do
curl -I https://api-chatbotempleados.dwn.com.do/health
```

## 5. Configurar WhatsApp vía Twilio

Requiere que `api-chatbotempleados.dwn.com.do` ya esté accesible públicamente por HTTPS (ver Pendiente).

En la consola de Twilio (Sandbox de WhatsApp para QA):

1. Messaging → Try it out → Send a WhatsApp message → pestaña **Sandbox settings**.
2. **When a message comes in**: `https://api-chatbotempleados.dwn.com.do/api/v1/webhook`, método **POST**.
3. Guardar. No hay verify token ni handshake: Twilio firma cada POST con `X-Twilio-Signature`, que el backend valida con el `TWILIO_AUTH_TOKEN`.
4. `TWILIO_WEBHOOK_BASE_URL` (ConfigMap) debe ser exactamente `https://api-chatbotempleados.dwn.com.do` o la validación de firma falla con 403.

Cada número de prueba debe unirse al sandbox enviando `join <código>` al `+1 415 523 8886` una vez.

## 6. Smoke test del flujo

1. Unir tu WhatsApp al sandbox (`join <código>` al `+1 415 523 8886`).
2. Enviar "Hola" al número del sandbox → bot pide cédula.
2. Enviar cédula registrada en `qa_eikon_k8s.empleados` → bot pide número de empleado.
3. Enviar número → bot confirma autenticación.
4. Login al portal: `https://chatbotempleados.dwn.com.do` con el admin sembrado.
5. Verificar que la sesión y conversación aparecen en el panel.

## 7. Rollback

```bash
# Revertir backend al deploy anterior
kubectl rollout undo deploy/chatbot-backend -n chatbot-qa

# O borrar todo el namespace (incluye PVCs y datos)
kubectl delete namespace chatbot-qa
```

## Notas

- **SQL Server**: no se despliega, es servidor externo. Validar conectividad desde un pod del namespace antes del deploy real: `kubectl run sqltest --rm -it --image=mcr.microsoft.com/mssql-tools -n chatbot-qa -- /opt/mssql-tools/bin/sqlcmd -S <host> -U <user> -P <pass> -Q "SELECT TOP 1 cedula FROM empleados"`.
- **Ollama postStart**: el primer pull de `mistral` descarga ~4 GB y puede tardar; el readiness probe espera a que `ollama list | grep mistral` pase, así que el Service no enruta hasta que está listo.
- **`letsencrypt-staging`**: los certificados QA no son confiables por los navegadores; usar `--insecure` o instalar el cert root del staging si hace falta. Pasar a `letsencrypt-prod` cuando QA esté estable.
- **Re-aplicar el seed-admin** falla si el admin ya existe (es esperado). Borrar el Job (`kubectl delete job/chatbot-seed-admin -n chatbot-qa`) si querés re-ejecutarlo con otros datos.
