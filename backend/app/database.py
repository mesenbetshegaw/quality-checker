from __future__ import annotations

import psycopg
from psycopg.rows import tuple_row

from app.config import DATABASE_URL
from app.models import FeedbackRecord
from app.schemas import FeedbackCreate


def initialize_database() -> None:
    """Create the feedback table if this is a fresh database."""
    with psycopg.connect(DATABASE_URL) as connection:
        connection.execute(
            '''
            CREATE TABLE IF NOT EXISTS feedback_records (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                mode VARCHAR(20) NOT NULL,
                prediction VARCHAR(80) NOT NULL,
                correct BOOLEAN NOT NULL,
                comment VARCHAR(1000),
                created_at TIMESTAMPTZ NOT NULL
            )
            '''
        )


def database_is_ready() -> bool:
    """Return whether PostgreSQL accepts a simple query."""
    with psycopg.connect(DATABASE_URL, connect_timeout=3) as connection:
        connection.execute('SELECT 1')
    return True


def append_feedback(item: FeedbackCreate, created_at: str) -> FeedbackRecord:
    """Insert feedback and return its database-generated identifier."""
    with psycopg.connect(DATABASE_URL, row_factory=tuple_row) as connection:
        row = connection.execute(
            '''
            INSERT INTO feedback_records (mode, prediction, correct, comment, created_at)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, mode, prediction, correct, comment, created_at
            ''',
            (item.mode, item.prediction, item.correct, item.comment, created_at),
        ).fetchone()
    if row is None:
        raise RuntimeError('PostgreSQL did not return the inserted feedback record.')
    return FeedbackRecord(
        id=row[0],
        mode=row[1],
        prediction=row[2],
        correct=row[3],
        comment=row[4],
        created_at=row[5].isoformat(),
    )
