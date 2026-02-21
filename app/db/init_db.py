"""
Database initialization — creates all tables defined in the ORM models.
Run this once to set up the schema (or use Alembic for migrations in production).
"""
from app.database import engine, Base

# Import all models so their metadata is registered before create_all
import app.models  # noqa: F401


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    print("✅ All tables created successfully.")


if __name__ == "__main__":
    init_db()
