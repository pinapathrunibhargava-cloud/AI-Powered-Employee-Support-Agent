FROM node:20-alpine AS builder

WORKDIR /app

COPY application/frontend/package.json application/frontend/package-lock.json ./
RUN npm ci

COPY application/frontend/ ./
ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
RUN npm run build

FROM nginx:1.27-alpine

COPY --from=builder /app/dist /usr/share/nginx/html
COPY deployment/docker/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
