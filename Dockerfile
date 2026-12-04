FROM python:3.11-slim
RUN useradd --create-home app
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p /app/data /app/logs && chown -R app:app /app
USER app
RUN python -m src.main download-files
CMD ["python", "-m", "src.main", "start"]
