# syntax=docker/dockerfile:1.7
# Multi-stage build para Next.js con output: "standalone"
# El bundle final es solo ~150 MB (sin dev deps ni el árbol completo de node_modules)

# ─── Stage 1: Dependencias ───────────────────────────────────────────────────
FROM node:20-alpine AS deps
WORKDIR /app

# Solo manifiestos para aprovechar el caché de Docker
COPY package.json package-lock.json* ./
RUN npm ci || npm install

# ─── Stage 2: Build ──────────────────────────────────────────────────────────
FROM node:20-alpine AS builder
WORKDIR /app

ENV NEXT_TELEMETRY_DISABLED=1

# rewrites() en next.config.mjs se evalúa en build time con output: standalone,
# así que BACKEND_URL queda HORNEADO en la imagen (el env de runtime se ignora).
# Default = Service interno del backend en K8s (estable, no depende del dominio
# público). En el cluster el frontend proxya /api/* a este Service.
ARG BACKEND_URL=http://chatbot-backend-service
ENV BACKEND_URL=${BACKEND_URL}

COPY --from=deps /app/node_modules ./node_modules
COPY . .

RUN npm run build

# ─── Stage 3: Runner (imagen final) ──────────────────────────────────────────
FROM node:20-alpine AS runner
WORKDIR /app

ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
ENV PORT=3000
ENV HOSTNAME=0.0.0.0

# Usuario sin privilegios
RUN addgroup --system --gid 1001 nodejs && \
    adduser --system --uid 1001 nextjs

# Copiar solo lo que el server standalone necesita
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static
COPY --from=builder --chown=nextjs:nodejs /app/public ./public

USER nextjs
EXPOSE 3000

# server.js viene del output standalone — incluye Next.js + handler de rewrites
CMD ["node", "server.js"]
