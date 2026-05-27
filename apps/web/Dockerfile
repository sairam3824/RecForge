FROM node:20-alpine

WORKDIR /workspace/apps/web

COPY apps/web/package.json apps/web/package-lock.json /workspace/apps/web/
RUN npm ci

COPY . /workspace

EXPOSE 3000

