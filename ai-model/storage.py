"""
Conversation log + feedback, stored in PostgreSQL (Neon).

Every question/answer is saved so you can see what visitors actually
ask and teach the bot what it got wrong (see review.py).

Logging never breaks the chat: if DATABASE_URL is missing or the
database is unreachable, the error is printed and the chat carries on.

Set CHAT_LOGGING=off to disable logging (e.g. while testing locally,
so your test questions don't end up in the review queue).
"""

import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    import psycopg2
except ImportError:
    psycopg2 = None


DATABASE_URL = os.getenv("DATABASE_URL")
ENABLED = (
    bool(DATABASE_URL)
    and psycopg2 is not None
    and os.getenv("CHAT_LOGGING", "on").lower() != "off"
)

MAX_TEXT = 1000

_table_ready = False


SCHEMA = """
CREATE TABLE IF NOT EXISTS chatbot_messages (
    id          UUID PRIMARY KEY,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    session_id  TEXT,
    question    TEXT NOT NULL,
    answer      TEXT,
    intent      TEXT,
    confidence  REAL,
    reason      TEXT,
    answered    BOOLEAN,
    feedback    SMALLINT,              -- 1 = helpful, -1 = not helpful
    reviewed    BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE INDEX IF NOT EXISTS chatbot_messages_review_idx
    ON chatbot_messages (reviewed, answered, feedback);
"""


def connect():
    return psycopg2.connect(DATABASE_URL, connect_timeout=10)


def _ensure_table(conn):
    global _table_ready
    if not _table_ready:
        with conn.cursor() as cur:
            cur.execute(SCHEMA)
        conn.commit()
        _table_ready = True


def log_message(message_id, session_id, question, result):
    """Called in the background after each /chat response."""

    if not ENABLED:
        return

    try:
        with connect() as conn:
            _ensure_table(conn)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO chatbot_messages
                        (id, session_id, question, answer, intent,
                         confidence, reason, answered)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        session_id = EXCLUDED.session_id,
                        question   = EXCLUDED.question,
                        answer     = EXCLUDED.answer,
                        intent     = EXCLUDED.intent,
                        confidence = EXCLUDED.confidence,
                        reason     = EXCLUDED.reason,
                        answered   = EXCLUDED.answered
                    """,
                    (
                        message_id,
                        session_id,
                        question[:MAX_TEXT],
                        (result.get("answer") or "")[:MAX_TEXT],
                        result.get("intent"),
                        result.get("confidence"),
                        result.get("reason"),
                        result.get("answered"),
                    ),
                )
        conn.close()
    except Exception as error:
        print(f"[storage] could not log message: {error}")


def save_feedback(message_id, helpful):
    """
    Returns True if saved.

    Upsert, because a fast click can arrive before the background
    log_message() insert has run; whichever comes second fills in
    the rest of the row.
    """

    if not ENABLED:
        return False

    try:
        with connect() as conn:
            _ensure_table(conn)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO chatbot_messages (id, question, feedback)
                    VALUES (%s, '', %s)
                    ON CONFLICT (id) DO UPDATE SET feedback = EXCLUDED.feedback
                    """,
                    (message_id, 1 if helpful else -1),
                )
        conn.close()
        return True
    except Exception as error:
        print(f"[storage] could not save feedback: {error}")
        return False
