FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
RUN useradd -m worker && mkdir data && chown worker:worker data
USER worker
CMD ["python","-m","app.main"]
