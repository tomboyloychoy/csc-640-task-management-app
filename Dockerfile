FROM node:22-alpine AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TAMANA_DATABASE_PATH=/var/data/tamana.db
WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --create-home --uid 10001 tamana \
    && mkdir -p /var/data \
    && chown tamana:tamana /var/data

COPY app ./app
COPY --from=frontend /frontend/dist ./frontend/dist
COPY tests/test_page.html ./tests/test_page.html

USER tamana
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM app AS acceptance
USER root
COPY requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY tests/test_acceptance.py ./tests/test_acceptance.py
ENV TAMANA_DATABASE_PATH=/tmp/tamana-acceptance-unused.db
USER tamana
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_acceptance.py"]

FROM app AS runtime
