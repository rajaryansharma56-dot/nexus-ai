
from app.database import SessionLocal


def get_db():
    """
    Provide a database session for each API request.
    Close the session after the request finishes.
    """

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()
