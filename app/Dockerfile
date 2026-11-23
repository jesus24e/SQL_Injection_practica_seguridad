FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir flask mysql-connector-python
COPY app.py .
COPY templates templates
COPY static static
CMD ["python", "app.py"]