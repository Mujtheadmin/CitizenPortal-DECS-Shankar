# ============================================================
# Stage 1 – "builder"
# Node is used here only to run any build tooling (e.g. Vite,
# PostCSS, asset hashing).  For this PoC the assets are plain
# HTML/CSS/JS, so the stage simply copies them.  Extend by
# running `npm ci && npm run build` here if a bundler is added.
# ============================================================
FROM node:20-alpine AS builder

WORKDIR /app

# If a package.json exists, install deps and build.
# COPY package*.json ./
# RUN npm ci --omit=dev
# RUN npm run build

# For the current PoC: just copy static files into /app/dist
COPY index.html styles.css app.js ./
RUN mkdir dist && cp index.html styles.css app.js dist/

# ============================================================
# Stage 2 – "runtime"
# Only the compiled static assets land in this final image.
# nginx:alpine is ~8 MB – drastically smaller attack surface
# vs a full Node image.
# ============================================================
FROM nginx:1.25-alpine AS runtime

# Remove the default nginx config to avoid conflicts
RUN rm /etc/nginx/conf.d/default.conf

# Inject our custom config which handles the /api/ proxy rewrite
COPY nginx.conf /etc/nginx/templates/default.conf.template

# Copy compiled assets from the builder stage only
COPY --from=builder /app/dist /usr/share/nginx/html

# BACKEND_HOST is substituted by envsubst at container start via
# the built-in nginx docker-entrypoint.sh template mechanism.
ENV BACKEND_HOST=backend

EXPOSE 80

# nginx:alpine default CMD uses envsubst on *.template configs then
# starts nginx in the foreground – no CMD override needed.
