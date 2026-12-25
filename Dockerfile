FROM node:22-alpine AS frontend-build
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend ./backend
COPY data ./data
COPY tests ./tests
COPY --from=frontend-build /ui/dist ./frontend/dist

EXPOSE 8794

CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8794"]
