FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
ENV DB_PATH=/app/data/students.db
RUN mkdir -p /app/data
VOLUME ["/app/data"]
CMD ["python", "app.py"]
