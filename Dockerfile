# Build stage: install the packages into a virtual environment.
FROM python:3.12-slim AS build

RUN python -m venv /venv
# Copied before the app code, so a code change does not reinstall everything.
COPY requirements.txt .
RUN /venv/bin/pip install --no-cache-dir -r requirements.txt

# Final stage: only the virtual environment and the app code.
FROM python:3.12-slim

# Show log lines at once, and do not write .pyc files.
ENV PATH="/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN useradd --system --no-create-home app

WORKDIR /app
COPY --from=build /venv /venv
COPY app ./app

USER app
EXPOSE 8000

# Slim images have no curl, so Python makes the request. An error status or a
# failed connection raises an exception, which marks the container unhealthy.
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"]

CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
