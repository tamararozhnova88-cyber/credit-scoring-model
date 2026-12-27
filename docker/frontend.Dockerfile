FROM nginx:1.28-alpine AS build
COPY docker/frontend/index.html /tmp/index.html
FROM nginx:1.28-alpine
COPY --from=build /tmp/index.html /usr/share/nginx/html/index.html
COPY docker/frontend/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 8080
