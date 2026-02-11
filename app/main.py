import logging
import time
from fastapi import FastAPI, Request
from app.api import collect
from app.db.init_db import init_db

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="YouTube Winning Pattern Detector API")

@app.on_event("startup")
def on_startup():
    # Initialize DB tables (MVP simplification)
    # In production, use Alembic migrations.
    try:
        init_db()
    except Exception as e:
        logger.error(f"DB Init failed: {e}")

# Include routers
app.include_router(collect.router, prefix="/api")

@app.get("/")
def health_check():
    return {"status": "ok", "service": "YouTube Pattern Detector"}

# EasyPanel / VPS often requires a health check endpoint
@app.get("/health")
def health():
    return {"status": "healthy"}
