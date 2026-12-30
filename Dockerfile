FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

# Install Tamil fonts and headless Chromium for 1-page A4 PDF export
# (pyswisseph3 ships prebuilt binary wheels with built-in JPL DE441, so no C compiler is required)
RUN apt-get update && apt-get install -y --no-install-recommends \
    chromium \
    fonts-lohit-taml \
    fonts-noto-core \
    fontconfig \
    && fc-cache -fv \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY astro_engine.py cities.py pdf_renderer.py security.py server.py LICENSE README.md ./
COPY static ./static

RUN useradd --create-home --shell /bin/bash appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8080

CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-8080}"]
