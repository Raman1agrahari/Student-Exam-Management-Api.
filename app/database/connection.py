import sqlite3
from pathlib import Path
from app.core.config import BASE_DIR, settings


def get_db_path() -> Path:
    path = Path(settings.SQLITE_DB_PATH)
    return path if path.is_absolute() else BASE_DIR / path


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id TEXT NOT NULL,
                topic TEXT,
                difficulty TEXT NOT NULL CHECK (difficulty IN ('easy', 'medium', 'hard')),
                question_text TEXT NOT NULL,
                options_json TEXT NOT NULL,
                correct_option INTEGER NOT NULL,
                marks INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS exams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                subject_id TEXT NOT NULL,
                duration_minutes INTEGER NOT NULL DEFAULT 30,
                easy_count INTEGER NOT NULL DEFAULT 0,
                medium_count INTEGER NOT NULL DEFAULT 0,
                hard_count INTEGER NOT NULL DEFAULT 0,
                is_published INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS exam_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                exam_id INTEGER NOT NULL REFERENCES exams(id),
                student_id TEXT NOT NULL,
                started_at TEXT NOT NULL,
                submitted_at TEXT,
                score INTEGER,
                status TEXT NOT NULL DEFAULT 'in_progress'
                    CHECK (status IN ('in_progress', 'submitted')),
                UNIQUE (exam_id, student_id)
            );

            CREATE TABLE IF NOT EXISTS attempt_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                attempt_id INTEGER NOT NULL REFERENCES exam_attempts(id) ON DELETE CASCADE,
                question_id INTEGER NOT NULL REFERENCES questions(id),
                display_order INTEGER NOT NULL,
                selected_option INTEGER
            );
            """
        )