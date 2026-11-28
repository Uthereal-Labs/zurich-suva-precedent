# The web app: built with Node, served by Caddy, which also sends /api to the API.
FROM node:24.11.1-slim AS build
WORKDIR /web
COPY src/web/package.json src/web/package-lock.json ./
RUN npm ci --ignore-scripts
COPY src/web ./
RUN npm run build

FROM caddy:2.10.2-alpine
COPY infra/app/Caddyfile /etc/caddy/Caddyfile
COPY --from=build /web/dist /srv
