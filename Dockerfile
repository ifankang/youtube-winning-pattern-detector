FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright (just the python package is enough as we are connecting to remote browser)
# But we might need the drivers if we use sync_playwright locally for some reason.
# Since we use remote CDP, we don't strictly need browsers installed, but strictly speaking 
# 'playwright install' installs browsers. We will skip it to save size/time as we rely on AgentBay.

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
