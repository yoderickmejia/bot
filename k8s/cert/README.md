# TLS con Let's Encrypt (cert-manager + Gateway API)

Certificado confiable para `api-chatbotempleados.dwn.com.do`, requerido para que
**Twilio** pueda entregar el webhook de WhatsApp por HTTPS.

## Requisitos previos (los provee INFRAESTRUCTURA)

1. **DNS**: registro `A` de `api-chatbotempleados.dwn.com.do` → IP pública del Gateway.
2. **Puerto :80 público**: Let's Encrypt lo usa para resolver el challenge HTTP-01.
3. **Puerto :443 público**: para servir HTTPS y para los POST entrantes de Twilio.
4. **cert-manager con soporte de Gateway API** habilitado
   (`--feature-gates=ExperimentalGatewayAPISupport=true` en versiones < 1.15).
   Verificar: `kubectl get pods -n cert-manager` y la versión instalada.

> Sin :80 público no se puede usar HTTP-01 → ver "Fallback DNS-01" más abajo.

## Orden de aplicación

```bash
# 1. ClusterIssuers (staging + prod). Necesita permisos cluster-scoped.
kubectl apply -f k8s/cert/clusterissuer.yaml

# 2. Certificate (arranca con letsencrypt-staging).
kubectl apply -f k8s/cert/certificate.yaml

# 3. Verificar emisión (puede tardar 1-2 min).
kubectl describe certificate chatbot-backend-tls -n gateway
kubectl get secret chatbot-backend-tls -n gateway

# 4. Cuando staging emita OK, cambiar issuerRef.name a letsencrypt-prod
#    en certificate.yaml y reaplicar:
kubectl apply -f k8s/cert/certificate.yaml
```

## Wiring del certificado al Gateway (tarea de INFRA)

El Gateway `nginx-gateway` (namespace `gateway`) es compartido/infra-owned. Su
listener :443 debe referenciar el Secret `chatbot-backend-tls`:

```yaml
listeners:
  - name: https
    port: 443
    protocol: HTTPS
    hostname: api-chatbotempleados.dwn.com.do
    tls:
      mode: Terminate
      certificateRefs:
        - name: chatbot-backend-tls
          namespace: gateway
```

> Alternativa Gateway API: anotar el Gateway con
> `cert-manager.io/cluster-issuer: letsencrypt-prod` y cert-manager genera el
> Certificate automáticamente para los listeners con TLS.

## Validación final (desde fuera de la red interna)

```bash
curl -i https://api-chatbotempleados.dwn.com.do/health   # 200 + cert TLS válido
```

## Fallback DNS-01 (si NO se puede abrir :80 público)

Reemplazar el bloque `solvers` de cada ClusterIssuer por un solver `dns01` del
proveedor que hostea `dwn.com.do`, usando un token de API **con privilegio
mínimo** (solo editar DNS de esa zona), guardado en un Secret en `cert-manager`.
DNS-01 no necesita puertos entrantes y soporta wildcard (`*.dwn.com.do`).
