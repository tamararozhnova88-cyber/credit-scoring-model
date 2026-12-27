FROM python:3.11-slim AS build
WORKDIR /build
COPY mlops/requirements-runtime.txt .
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r requirements-runtime.txt
FROM python:3.11-slim AS dvc
WORKDIR /app
RUN pip install --no-cache-dir 'dvc[s3]>=3.50,<4'
COPY .dvc .dvc
COPY dvc.yaml dvc.lock ./
COPY data/raw/UCI_Credit_Card.csv.dvc data/raw/
ENTRYPOINT ["dvc"]
FROM python:3.11-slim AS runtime
ENV PATH="/opt/venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY --from=build /opt/venv /opt/venv
COPY src src
COPY mlops mlops
COPY models/neural models/neural
COPY models/challenger models/challenger
RUN useradd --uid 10001 --no-create-home scoring
USER 10001
EXPOSE 8000
CMD ["uvicorn","mlops.serve:app","--host","0.0.0.0","--port","8000"]
