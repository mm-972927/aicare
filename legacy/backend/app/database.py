# app/database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

# Enable thread pooling compatibility flags if executing on a local SQLite instance
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
else:
    connect_args = {}

engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    """
    Dependency provider to yield clear database transaction states 
    per request context, ensuring clean cleanup cycles.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()