FROM python:3.13-slim

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Copy project metadata for dependency installation (layer cache)
COPY pyproject.toml .

# Install all dependencies into the system Python (no venv needed in container)
RUN uv pip install --system --no-cache \
    "fastapi[standard]" "uvicorn[standard]" \
    sqlalchemy aiosqlite alembic \
    pydantic pydantic-settings \
    "python-jose[cryptography]" "passlib[bcrypt]" bcrypt \
    aiosmtplib apscheduler redis asyncpg \
    httpx websockets python-multipart

# Copy full source
COPY . .

# Run Alembic migrations then start Uvicorn
CMD ["sh", "-c", "python -m alembic upgrade head && uvicorn src.main:app --host 0.0.0.0 --port 8000"]
