FROM apache/airflow:2.10.5-python3.11
COPY mlops/requirements-*.txt /tmp/
RUN pip install --no-cache-dir 'torch>=2.5,<2.9' --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir 'apache-airflow==2.10.5' -r /tmp/requirements-training.txt
