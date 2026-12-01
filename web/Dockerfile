FROM node:22-slim
WORKDIR /app
COPY package.json ./
RUN npm install
COPY . .
# rewrites do Next são fixados no build: API_URL precisa existir aqui
ARG API_URL
ENV API_URL=${API_URL}
RUN npm run build
CMD ["sh", "-c", "npx next start -H 0.0.0.0 -p ${PORT:-3000}"]
