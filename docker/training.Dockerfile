FROM python:3.11-slim AS build
WORKDIR /build
COPY mlops/requirements-*.txt ./
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r requirements-training.txt
FROM python:3.11-slim
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1
WORKDIR /app
COPY --from=build /opt/venv /opt/venv
COPY src src
COPY scripts scripts
COPY mlops mlops
COPY .dvc .dvc
COPY dvc.yaml dvc.lock ./
COPY data/raw/UCI_Credit_Card.csv.dvc data/raw/
CMD ["python","-m","mlops.train_bundle"]
