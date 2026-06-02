# 📋 Lista de Tareas – Chatbot RRHH (WhatsApp + Ollama)

---

## 🗄️ FASE 1 – Base de Datos

- [ ] usar base de datos `qa_eikon_k8s` en sqlserver
- [ ] consultar la tabla `empleados` con todos los campos especificados
- [ ] Crear base de datos `chatbot_dwn` en PostgreSQL
- [ ] Crear tabla `sesiones` (con campo JSONB `paso_temporal` y expiración de 20 min)
- [ ] Crear tabla `solicitudes`
- [ ] Crear tabla `conversaciones` (con campos JSONB)
- [ ] Crear tabla `admins`
- [ ] Escribir script SQL con datos de ejemplo (mínimo 3 empleados)
- [ ] Verificar índices únicos en `cedula`, `numero_empleado` y `telefono_whatsapp`

---

## ⚙️ FASE 2 – Configuración del Proyecto

- [ ] Crear estructura de carpetas del proyecto (FastAPI)
- [ ] Crear archivo `.env` con todas las variables de entorno requeridas
- [ ] Configurar `requirements.txt` con todas las dependencias
- [ ] Configurar dos engines de SQLAlchemy (uno por base de datos)
- [ ] Instalar y verificar que Ollama corre en `localhost:11434`
- [ ] Descargar modelo LLM en Ollama (`llama2` o `mistral`)

---

## 🔐 FASE 3 – Autenticación y Sesiones

- [ ] Implementar lógica de creación de sesión en `gestion_db`
- [ ] Implementar detección de sesión activa por `telefono_whatsapp`
- [ ] Implementar expiración automática a los 20 minutos de inactividad
- [ ] Actualizar `ultimo_mensaje` y `expira_en` en cada interacción
- [ ] Implementar flujo de autenticación en 3 pasos (saludo → cédula → número de empleado)
- [ ] Guardar cédula temporalmente en `paso_temporal` (JSONB) durante el flujo
- [ ] Validar coincidencia cédula + número de empleado en `rrhh_db`
- [ ] Actualizar `telefono_whatsapp` en `rrhh_db` si el campo está vacío al autenticarse
- [ ] Manejar reinicio del flujo si la sesión expiró

---

## 🤖 FASE 4 – Integración con Ollama

- [ ] Crear función que construye el prompt de sistema completo para Ollama
  - [ ] Incluir identidad del asistente ("RHRobot")
  - [ ] Incluir reglas absolutas del bot
  - [ ] Incluir datos del empleado autenticado (si aplica)
  - [ ] Incluir historial de últimos 5 mensajes
  - [ ] Incluir mensaje nuevo del empleado
  - [ ] Incluir listado de acciones JSON disponibles
- [ ] Implementar llamada `POST /api/generate` a Ollama con temperatura 0.3
- [ ] Implementar parser del JSON devuelto por Ollama
- [ ] Implementar manejo de errores si Ollama devuelve JSON inválido
- [ ] Mapear cada acción JSON a su función en el backend:
  - [ ] `responder` → enviar mensaje directo al empleado
  - [ ] `consultar_bd` → consultar campo en `rrhh_db` y devolver dato
  - [ ] `crear_solicitud` → insertar registro en tabla `solicitudes`
  - [ ] `consultar_solicitudes` → filtrar solicitudes por cédula
  - [ ] `pedir_datos` → solicitar información adicional al empleado
  - [ ] `ayuda` → enviar lista de comandos y ejemplos

---

## 📲 FASE 5 – Integración con WhatsApp

- [ ] Configurar WhatsApp Cloud API (Meta) o Twilio
- [ ] Implementar verificación del webhook (GET con `VERIFY_TOKEN`)
- [ ] Implementar recepción de mensajes entrantes (POST `/webhook/whatsapp`)
- [ ] Implementar envío de mensajes de texto al empleado
- [ ] Implementar envío de archivos PDF por WhatsApp
- [ ] Manejar tipos de mensaje no soportados (audio, imagen, etc.)

---

## 🌐 FASE 6 – Endpoints del Backend (API REST)

- [ ] `POST /webhook/whatsapp` – Flujo completo: recibir → Ollama → acción → responder
- [ ] `GET /portal/solicitudes` – Listar solicitudes (admin)
- [ ] `PUT /portal/solicitudes/{id}/estado` – Cambiar estado de solicitud
- [ ] `POST /portal/solicitudes/{id}/enviar-pdf` – Enviar PDF al empleado vía WhatsApp
- [ ] `GET /portal/sesiones` – Listar sesiones activas
- [ ] `DELETE /portal/sesiones/{telefono}` – Revocar sesión manualmente
- [ ] `GET /portal/conversaciones/{cedula}` – Ver historial de conversación

---

## 🔒 FASE 7 – Seguridad del Portal Admin

- [ ] Implementar login de administrador con JWT (`python-jose`)
- [ ] Implementar hashing de contraseña con `passlib`
- [ ] Proteger todos los endpoints `/portal/*` con autenticación JWT
- [ ] Validar roles de administrador en cada endpoint protegido

---

## 🖥️ FASE 8 – Frontend del Portal Web

- [ ] Crear página de login para administradores
- [ ] Crear panel de solicitudes (tabla con filtros por estado y tipo)
- [ ] Crear vista de detalle de solicitud con botón para cambiar estado
- [ ] Crear vista de sesiones activas (con opción de revocar)
- [ ] Crear vista de historial de conversación por cédula
- [ ] Implementar llamadas a la API REST del backend desde el frontend

---

## 🐳 FASE 9 – Docker y Despliegue

- [ ] Escribir `Dockerfile` para el backend FastAPI
- [ ] Escribir `docker-compose.yml` con servicios:
  - [ ] Backend (FastAPI)
  - [ ] PostgreSQL para `rrhh_db`
  - [ ] PostgreSQL para `gestion_db`
  - [ ] Ollama (o instrucciones para instalación local)
- [ ] Configurar volúmenes persistentes para las bases de datos
- [ ] Verificar que todos los servicios se comunican correctamente dentro de Docker

---

## 📝 FASE 10 – Documentación

- [ ] Escribir `README.md` con:
  - [ ] Descripción del proyecto y arquitectura
  - [ ] Requisitos previos
  - [ ] Instrucciones de instalación local
  - [ ] Instrucciones de despliegue con Docker
  - [ ] Guía de configuración de WhatsApp API
  - [ ] Guía de configuración de Ollama y modelos
  - [ ] Ejemplos de uso del chatbot

---

## ✅ FASE 11 – Pruebas

- [ ] Probar flujo de autenticación completo (3 pasos)
- [ ] Probar expiración de sesión a los 20 minutos
- [ ] Probar cada acción JSON que devuelve Ollama
- [ ] Probar consulta de datos del empleado
- [ ] Probar creación y consulta de solicitudes
- [ ] Probar envío de PDF por WhatsApp
- [ ] Probar acceso al portal admin (login, panel, historial)
- [ ] Probar que el bot no filtra información de otros empleados