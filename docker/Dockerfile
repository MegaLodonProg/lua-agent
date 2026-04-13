FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8080
RUN apt-get update && \
    apt-get install -y lua5.4 && \
    rm -rf /var/lib/apt/lists/*
CMD ["python", "main.py"]
