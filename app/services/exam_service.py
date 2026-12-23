import json
from datetime import datetime, timezone
from fastapi import HTTPException
from app.database.connection import get_connection
from app.schemas.exam import (
    BulkQuestionCreate,
    BulkQuestionResponse,
    ExamCreate,
    ExamResultResponse,
    QuestionCreate,
    QuestionResponse,
    QuestionStudentView,
    StartExamResponse,
)

def create_question(payload: QuestionCreate) -> QuestionResponse:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO questions (
                subject_id, topic, difficulty, question_text, options_json, correct_option, marks
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.subject_id,
                payload.topic,
                payload.difficulty,
                payload.question_text,
                json.dumps(payload.options),
                payload.correct_option,
                payload.marks,
            ),
        )
        q_id = cur.lastrowid

    return QuestionResponse(
        id=q_id,
        subject_id=payload.subject_id,
        topic=payload.topic,
        difficulty=payload.difficulty,
        question_text=payload.question_text,
        options=payload.options,
        correct_option=payload.correct_option,
        marks=payload.marks,
    )

def create_questions_bulk(payload: BulkQuestionCreate):
    created_questions = []

    with get_connection() as conn:

        for question_data in payload.questions:

            cur = conn.execute(
                """
                INSERT INTO questions (
                    subject_id,
                    topic,
                    difficulty,
                    question_text,
                    options_json,
                    correct_option,
                    marks
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    question_data.subject_id,
                    question_data.topic,
                    question_data.difficulty,
                    question_data.question_text,
                    json.dumps(question_data.options),
                    question_data.correct_option,
                    question_data.marks,
                ),
            )

            question_id = cur.lastrowid

            created_questions.append(
                QuestionResponse(
                    id=question_id,
                    subject_id=question_data.subject_id,
                    topic=question_data.topic,
                    difficulty=question_data.difficulty,
                    question_text=question_data.question_text,
                    options=question_data.options,
                    correct_option=question_data.correct_option,
                    marks=question_data.marks,
                )
            )

    return {
        "created_count": len(created_questions),
        "questions": created_questions
    }

def get_question_counts(subject_id: str) -> dict:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT difficulty, COUNT(*) AS total
            FROM questions
            WHERE subject_id = ?
            GROUP BY difficulty
            """,
            (subject_id,),
        ).fetchall()
# "select user_id from users where user_id = '1"' and password = 'password' --'"
    counts = {"easy": 0, "medium": 0, "hard": 0}
    for row in rows:
        counts[row["difficulty"]] = row["total"]
    return {"subject_id": subject_id, "counts": counts}


def create_exam(payload: ExamCreate) -> dict:
    counts = get_question_counts(payload.subject_id)["counts"]
    for level, needed in [
        ("easy", payload.easy_count),
        ("medium", payload.medium_count),
        ("hard", payload.hard_count),
    ]:
        if needed > counts[level]:
            raise HTTPException(
                status_code=400,
                detail=f"Not enough '{level}' questions for {payload.subject_id}: need {needed}, have {counts[level]}",
            )

    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO exams (
                title, subject_id, duration_minutes, easy_count, medium_count, hard_count, is_published
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.title,
                payload.subject_id,
                payload.duration_minutes,
                payload.easy_count,
                payload.medium_count,
                payload.hard_count,
                1 if payload.is_published else 0,
            ),
        )
        exam_id = cur.lastrowid

    return {
        "id": exam_id,
        **payload.model_dump(),
    }


def _fetch_paper_questions(conn, attempt_id: int) -> list[QuestionStudentView]:
    rows = conn.execute(
        """
        SELECT aq.question_id, aq.display_order, q.difficulty, q.question_text, q.options_json, q.marks
        FROM attempt_questions aq
        JOIN questions q ON q.id = aq.question_id
        WHERE aq.attempt_id = ?
        ORDER BY aq.display_order ASC
        """,
        (attempt_id,),
    ).fetchall()

    return [
        QuestionStudentView(
            id=r["question_id"],
            display_order=r["display_order"],
            difficulty=r["difficulty"],
            question_text=r["question_text"],
            options=json.loads(r["options_json"]),
            marks=r["marks"],
        )
        for r in rows
    ]


def start_exam(exam_id: int, student_id: str) -> StartExamResponse:
    with get_connection() as conn:
        exam = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not exam:
            raise HTTPException(status_code=404, detail="Exam not found")
        if not exam["is_published"]:
            raise HTTPException(status_code=400, detail="Exam is not published")

        existing = conn.execute(
            "SELECT * FROM exam_attempts WHERE exam_id = ? AND student_id = ?",
            (exam_id, student_id),
        ).fetchone()

        if existing:
            if existing["status"] == "submitted":
                raise HTTPException(status_code=400, detail="Exam already submitted")
            questions = _fetch_paper_questions(conn, existing["id"])
            return StartExamResponse(
                attempt_id=existing["id"],
                exam_id=exam_id,
                title=exam["title"],
                duration_minutes=exam["duration_minutes"],
                started_at=existing["started_at"],
                questions=questions,
            )

        selected_questions = []
        for level, limit in [
            ("easy", exam["easy_count"]),
            ("medium", exam["medium_count"]),
            ("hard", exam["hard_count"]),
        ]:
            if limit > 0:
                rows = conn.execute(
                    """
                    SELECT * FROM questions
                    WHERE subject_id = ? AND difficulty = ?
                    ORDER BY RANDOM()
                    LIMIT ?
                    """,
                    (exam["subject_id"], level, limit),
                ).fetchall()
                if len(rows) < limit:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Not enough '{level}' questions available to start exam",
                    )
                selected_questions.extend(rows)

        started_at = datetime.now(timezone.utc).isoformat()
        cur = conn.execute(
            """
            INSERT INTO exam_attempts (exam_id, student_id, started_at, status)
            VALUES (?, ?, ?, 'in_progress')
            """,
            (exam_id, student_id, started_at),
        )
        attempt_id = cur.lastrowid

        for idx, q in enumerate(selected_questions, start=1):
            conn.execute(
                """
                INSERT INTO attempt_questions (attempt_id, question_id, display_order)
                VALUES (?, ?, ?)
                """,
                (attempt_id, q["id"], idx),
            )

        questions = _fetch_paper_questions(conn, attempt_id)
        return StartExamResponse(
            attempt_id=attempt_id,
            exam_id=exam_id,
            title=exam["title"],
            duration_minutes=exam["duration_minutes"],
            started_at=started_at,
            questions=questions,
        )


def submit_exam(exam_id: int, student_id: str, answers: dict[int, int]) -> ExamResultResponse:
    with get_connection() as conn:
        attempt = conn.execute(
            "SELECT * FROM exam_attempts WHERE exam_id = ? AND student_id = ?",
            (exam_id, student_id),
        ).fetchone()
        if not attempt:
            raise HTTPException(status_code=404, detail="Exam attempt not found")
        if attempt["status"] == "submitted":
            raise HTTPException(status_code=400, detail="Exam already submitted")

        for q_id, chosen_opt in answers.items():
            conn.execute(
                """
                UPDATE attempt_questions
                SET selected_option = ?
                WHERE attempt_id = ? AND question_id = ?
                """,
                (chosen_opt, attempt["id"], q_id),
            )

        rows = conn.execute(
            """
            SELECT aq.selected_option, q.correct_option, q.marks, q.difficulty
            FROM attempt_questions aq
            JOIN questions q ON q.id = aq.question_id
            WHERE aq.attempt_id = ?
            """,
            (attempt["id"],),
        ).fetchall()

        score = 0
        total_marks = 0
        breakdown = {
            "easy": {"earned": 0, "max": 0},
            "medium": {"earned": 0, "max": 0},
            "hard": {"earned": 0, "max": 0},
        }

        for r in rows:
            level = r["difficulty"]
            marks = r["marks"]
            total_marks += marks
            breakdown[level]["max"] += marks
            if r["selected_option"] is not None and r["selected_option"] == r["correct_option"]:
                score += marks
                breakdown[level]["earned"] += marks

        submitted_at = datetime.now(timezone.utc).isoformat()
        conn.execute(
            """
            UPDATE exam_attempts
            SET submitted_at = ?, score = ?, status = 'submitted'
            WHERE id = ?
            """,
            (submitted_at, score, attempt["id"]),
        )

        return ExamResultResponse(
            attempt_id=attempt["id"],
            exam_id=exam_id,
            student_id=student_id,
            score=score,
            total_marks=total_marks,
            breakdown_by_difficulty=breakdown,
        )