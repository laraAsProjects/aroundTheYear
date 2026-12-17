FROM node:20-alpine
# ImageMagick only for scripts/prepare-photos.sh, in case photos are prepared on the server
RUN apk add --no-cache imagemagick imagemagick-jpeg imagemagick-heic
WORKDIR /app
COPY server.js package.json ./
COPY public ./public
COPY scripts/prepare-photos.sh ./scripts/
# /data (password, photos, house drawing) is mounted from the server, never part of the image
RUN mkdir -p /data && chown node:node /data
ENV DATA_DIR=/data PORT=3000
USER node
EXPOSE 3000
CMD ["node", "server.js"]
