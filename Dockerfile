FROM python:3.14-slim

ARG DATA_BASE_URL=https://huggingface.co/datasets/linhct05/vietnam-procurement-dashboard-data/resolve/main

# LightGBM requires libgomp1; curl fetches pre-built data artifacts from HF Dataset
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 curl \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 user
WORKDIR /app

COPY requirements-ui.txt ./
RUN pip install --no-cache-dir -r requirements-ui.txt

COPY --chown=user:user src ./src
COPY --chown=user:user config ./config
COPY --chown=user:user scripts/demo.sql ./scripts/demo.sql

# Fetch pre-built DuckDB database, LightGBM planner model, and report tables
RUN mkdir -p data/processed reports/tables \
    && curl -fSL --retry 3 "${DATA_BASE_URL}/dashboard.duckdb" -o data/processed/dashboard.duckdb \
    && curl -fSL --retry 3 "${DATA_BASE_URL}/planner_model.joblib" -o data/processed/planner_model.joblib \
    && curl -fSL --retry 3 "${DATA_BASE_URL}/tables.tar.gz" -o /tmp/tables.tar.gz \
    && tar -xzf /tmp/tables.tar.gz -C reports/tables \
    && rm -f /tmp/tables.tar.gz \
    && chown -R user:user data reports

USER user
ENV HOST=0.0.0.0 \
    PORT=10000 \
    DUCKDB_MEMORY_LIMIT=180MB \
    DUCKDB_THREADS=2 \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib

EXPOSE 10000

CMD ["python", "-m", "src.ui"]
