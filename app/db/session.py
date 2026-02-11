from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import settings

# Supabase requires sslmode=require usually, ensuring it's handled if needed by connection string
# replacing postgres:// with postgresql:// if present to make SQLAlchemy happy
db_url = settings.DATABASE_URL.replace("postgres://", "postgresql://") if settings.DATABASE_URL else ""

engine = create_engine(db_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
