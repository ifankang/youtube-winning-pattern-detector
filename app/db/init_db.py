from app.db.session import engine, Base
from app.db.models import Run, Video, Template
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def init_db():
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized.")

if __name__ == "__main__":
    init_db()
