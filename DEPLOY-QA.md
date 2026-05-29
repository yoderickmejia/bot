# Despliegue QA — Chatbot RRHH

Guía paso a paso para desplegar el chatbot al cluster Kubernetes QA. Todos los manifests viven en `k8s/` y apuntan al namespace `chatbot-qa`.

## Estado actual

Cluster QA (`kubernetes-admin@cluster.local`) desplegado el 2026-05-21:

| Componente | URL / Servicio | Estado |
|---|---|---|
| Frontend | http://chatbot-qa.dwn.com.do | Running 2/2 |
| Backend API | http://api-chatbot-qa.dwn.com.do | Running 2/2 |
| Webhook WhatsApp | http://api-chatbot-qa.dwn.com.do/api/v1/webhook | Verify token OK |
| Postgres | postgres-service:5432 (chatbot_dwn) | Migrado a head |
| Ollama | ollama-service:11434 (mistral) | 4.4 GB cargado |
| Admin inicial | admin@dwn.com.do / Chatbot2026! | Login OK |

**Registry**: `gitea.dwn.com.do/admin/chatbot-{backend,frontend}:qa` (HTTP, sin TLS).
**Gateway**: compartido `gateway/nginx-gateway` (HTTP-only, IP `172.16.130.206`).

### Pendiente

- **HTTPS**: el Gateway solo expone HTTP:80. Meta Cloud API requiere HTTPS — hay que terminar TLS en un proxy externo (Cloudflare, NGINX upstream) o agregar listener HTTPS al Gateway con certificados manuales (Let's Encrypt no funciona porque el cluster no es alcanzable desde internet en :80).
- **SQL Server `qa_eikon_lab`**: usuario `jgomez` da `Login failed 4060` desde el cluster. Validar con DBA que el user tenga `db_datareader` sobre `qa_eikon_lab` y que el firewall del SQL Server (172.16.215.13:31433) acepte la IP de salida del cluster.
- **Webhook Meta**: configurar callback URL `https://api-chatbot-qa.dwn.com.do/api/v1/webhook` con el verify token del Secret (`whatsapp-verify-token`) UNA VEZ que esté HTTPS público.

## 0. Pre-requisitos

- `kubectl` configurado contra el cluster QA (`kubectl config current-context`).
- Acceso al container registry (Docker Hub / GHCR / registry interno).
- `cert-manager` instalado en el cluster con `ClusterIssuer` `letsencrypt-staging`.
- `ingress-nginx` instalado.
- Un `StorageClass` por defecto (revisar con `kubectl get sc`). Si no se llama `standard`, ajustar `k8s/postgres/pvc.yaml` y `k8s/ollama/pvc.yaml`.
- DNS apuntando a la IP del Ingress:
  - `chatbot-qa.dwn.com.do` → frontend
  - `api-chatbot-qa.dwn.com.do` → backend (webhook de WhatsApp)
- SQL Server externo (`qa_eikon_lab`) alcanzable desde el cluster con usuario read-only.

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
  --build-arg BACKEND_URL=https://api-chatbot-qa.dwn.com.do \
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
curl -I https://chatbot-qa.dwn.com.do
curl -I https://api-chatbot-qa.dwn.com.do/health
```

## 5. Configurar WhatsApp Cloud API

En el panel de Meta Developers:

1. App → WhatsApp → Configuration → Webhook.
2. Callback URL: `https://api-chatbot-qa.dwn.com.do/webhook/whatsapp`
3. Verify Token: el mismo valor que `whatsapp-verify-token` del Secret.
4. Subscribe a `messages`.

Probá el handshake desde el panel; debe responder 200 con el `hub.challenge`.

## 6. Smoke test del flujo

1. Enviar "Hola" desde un WhatsApp al número configurado → bot pide cédula.
2. Enviar cédula registrada en `qa_eikon_lab.empleados` → bot pide número de empleado.
3. Enviar número → bot confirma autenticación.
4. Login al portal: `https://chatbot-qa.dwn.com.do` con el admin sembrado.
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
