FROM python:3.13-slim
WORKDIR /app
COPY requirements-backend.txt .
RUN pip install --no-cache-dir -r requirements-backend.txt
COPY pyproject.toml README.md ./
COPY src/backend ./src/backend
COPY alembic.ini ./
COPY db ./db
RUN pip install --no-cache-dir --no-deps . && useradd --create-home dalasu
USER dalasu
EXPOSE 8000
CMD ["uvicorn", "backend.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
