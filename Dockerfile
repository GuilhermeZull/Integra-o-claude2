# Site + API num só container (Hugging Face Spaces, Render, Fly, etc.)
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json ./
RUN npm install
COPY web/ .
ENV STATIC_EXPORT=1
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements-cloud.txt .
RUN pip install --no-cache-dir -r requirements-cloud.txt
COPY backend/app ./app
COPY --from=web /web/out ./static
RUN mkdir -p /app/data && chmod -R 777 /app
ENV PROVIDER=hf
ENV PORT=7860
EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
