# Base commune : Node et les dépendances
FROM node:26-alpine AS base
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

# Développement : serveur Vite avec rechargement instantané
FROM base AS dev
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev"]

# Construction de la version finale
FROM base AS build
COPY . .
RUN npm run build

# Production : fichiers compilés servis par nginx
FROM nginx:alpine AS prod
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
