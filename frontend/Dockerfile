# --- Stage 1: build the React app -------------------------------------
FROM node:20-alpine AS build

WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build            # outputs static files to /app/dist

# --- Stage 2: serve with nginx ----------------------------------------
FROM nginx:alpine

# SPA + /api proxy config
COPY nginx.conf /etc/nginx/conf.d/default.conf
# Built static assets
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
