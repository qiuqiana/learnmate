FROM python:3.13-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false
COPY requirements-app.txt ./
RUN pip install --no-cache-dir -r requirements-app.txt
COPY learnmate ./learnmate
COPY ai_app ./ai_app
COPY examples ./examples
COPY evals ./evals
COPY scripts ./scripts
RUN mkdir -p /app/data /app/.model_cache
EXPOSE 8000 8501
CMD ["python", "-m", "uvicorn", "learnmate.api:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
