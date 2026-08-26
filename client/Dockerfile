FROM node:20-alpine AS build

WORKDIR /app

COPY package.json package-lock.json* ./
COPY client/package.json ./client/package.json
COPY shared/package.json ./shared/package.json
COPY client ./client
COPY shared ./shared

RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

WORKDIR /app/client
ARG VITE_API_BASE_URL=
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN npm run build

FROM nginx:1.27-alpine
COPY client/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/client/dist /usr/share/nginx/html
EXPOSE 80
