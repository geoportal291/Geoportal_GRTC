FROM node:20-bookworm-slim AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm install

COPY . .

ARG REACT_APP_API_BASE=https://geoportal-backend-octubre-0b2x-yv3d-w0mi.fly.dev
ENV REACT_APP_API_BASE=${REACT_APP_API_BASE}
ENV GENERATE_SOURCEMAP=false

RUN npm run build

FROM nginx:alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/build/ /usr/share/nginx/html/

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
