# Builds the interface and serves it with Nginx, which also proxies the API.
FROM node:22-alpine AS build
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY deploy/nginx.prod.conf.template /etc/nginx/templates/default.conf.template
