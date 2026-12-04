FROM python:3.12-slim
WORKDIR /demo
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY models models
COPY seeds seeds
COPY profiles.yml dbt_project.yml replay.py ./
CMD ["python", "replay.py"]
