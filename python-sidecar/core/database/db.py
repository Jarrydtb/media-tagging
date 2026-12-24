import os
from pathlib import Path
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker, Session
from core.database.models import Base


class Database:

    def __init__(self, database_url: Path):
        # Make parent directory if not exists.
        database_url.parent.mkdir(parents=True, exist_ok=True)
        # Initialise SQLite database engine (stored locally in your app directory)
        self.engine = create_engine(
            URL.create("sqlite", database=str(database_url)),
            connect_args={"check_same_thread": False},
            echo=False
        )
        self.SessionLocal = sessionmaker(bind=self.engine, expire_on_commit=False)

    def initialise(self):
        # Create tables in the database
        Base.metadata.create_all(self.engine)

    def get_session(self) -> Session:
        return self.SessionLocal()

    def close(self):
        self.engine.dispose()