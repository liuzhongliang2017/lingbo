# =============================================================================
# LingBo Nginx — reverse proxy
# =============================================================================
# Slim Alpine image with our custom configs baked in.
# Certs are mounted at runtime (we don't bake them).
# =============================================================================

FROM nginx:1.27-alpine

LABEL maintainer="lingbo-devops@lingbo.example.com" \
      description="Nginx reverse proxy for LingBo MVP (frontend + API)"

# Remove default config shipped with base image
RUN rm -f /etc/nginx/conf.d/default.conf

# Add runtime directory for ACME challenges (certbot)
RUN mkdir -p /var/www/certbot /var/cache/nginx /var/log/nginx

# Non-root: nginx alpine ships with the `nginx` user, but we make it explicit
# and writable for cache / certbot challenge directory
RUN chown -R nginx:nginx /var/cache/nginx /var/log/nginx /var/www/certbot

# Healthcheck
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD wget --spider -q http://localhost/health || exit 1

EXPOSE 80 443

# nginx:alpine already starts as foreground master
CMD ["nginx", "-g", "daemon off;"]
