# =============================================================================
# LingBo Frontend — Next.js 14
# =============================================================================
# Multi-stage build:
#   - deps:    install node_modules
#   - dev:     next dev with Turbopack (live reload)
#   - builder: next build
#   - prod:    standalone server (or `next start`)
# =============================================================================

# -----------------------------------------------------------------------------
# Deps: install all dependencies (cached layer)
# -----------------------------------------------------------------------------
FROM node:20-alpine AS deps

WORKDIR /app

# libc6-compat for sharp / native modules on Alpine
RUN apk add --no-cache libc6-compat

COPY frontend/package.json frontend/package-lock.json* frontend/yarn.lock* frontend/pnpm-lock.yaml* ./
RUN \
  if [ -f yarn.lock ]; then yarn --frozen-lockfile; \
  elif [ -f package-lock.json ]; then npm ci; \
  elif [ -f pnpm-lock.yaml ]; then corepack enable pnpm && pnpm i --frozen-lockfile; \
  else npm install; \
  fi

# -----------------------------------------------------------------------------
# Dev: next dev (live reload, source mounted as volume)
# -----------------------------------------------------------------------------
FROM node:20-alpine AS dev

WORKDIR /app
RUN apk add --no-cache libc6-compat wget

ENV NODE_ENV=development \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0

COPY --from=deps /app/node_modules ./node_modules
COPY frontend/ ./

EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD wget --spider -q http://localhost:3000/ || exit 1

CMD ["npm", "run", "dev"]

# -----------------------------------------------------------------------------
# Builder: production build
# -----------------------------------------------------------------------------
FROM node:20-alpine AS builder

WORKDIR /app
RUN apk add --no-cache libc6-compat

ENV NEXT_TELEMETRY_DISABLED=1

COPY --from=deps /app/node_modules ./node_modules
COPY frontend/ ./

# Build-time public env vars must be inlined at build
ARG NEXT_PUBLIC_API_BASE
ARG NEXT_PUBLIC_WS_BASE
ENV NEXT_PUBLIC_API_BASE=$NEXT_PUBLIC_API_BASE \
    NEXT_PUBLIC_WS_BASE=$NEXT_PUBLIC_WS_BASE

RUN npm run build

# -----------------------------------------------------------------------------
# Prod: minimal runtime (standalone if enabled, else next start)
# -----------------------------------------------------------------------------
FROM node:20-alpine AS prod

WORKDIR /app
RUN apk add --no-cache libc6-compat wget curl tini

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0

# Create non-root user
RUN addgroup --system --gid 10001 nodejs && \
    adduser  --system --uid 10001 --ingroup nodejs nextjs

# Copy standalone server if available (smaller image), else fall back to .next/
COPY --from=builder --chown=nextjs:nodejs /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs

EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD wget --spider -q http://localhost:3000/ || exit 1

# If using standalone: ["node", "server.js"]
# If using next start: ["npx", "next", "start", "-p", "3000"]
ENTRYPOINT ["/sbin/tini", "--"]
CMD ["node", "server.js"]
