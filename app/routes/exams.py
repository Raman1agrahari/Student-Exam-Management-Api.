from fastapi import APIRouter, Query
from app.schemas.exam import (
    BulkQuestionCreate,
    BulkQuestionResponse,
    ExamCreate,
    ExamResponse,
    ExamResultResponse,
    ExamSubmitRequest,
    QuestionCreate,
    QuestionResponse,
    StartExamResponse,
)
from app.services import exam_service

router = APIRouter(prefix="/exams", tags=["Exams & Question Bank"])


@router.post("/questions", response_model=QuestionResponse, status_code=201)
def add_question(payload: QuestionCreate):
    return exam_service.create_question(payload)


@router.post("/questions/bulk", response_model=BulkQuestionResponse, status_code=201)
def add_questions_bulk(payload: BulkQuestionCreate):
    return exam_service.create_questions_bulk(payload)


@router.get("/questions/stats")
def question_stats(subject_id: str = Query(...)):
    return exam_service.get_question_counts(subject_id)


@router.post("", response_model=ExamResponse, status_code=201)
def create_exam(payload: ExamCreate):
    return exam_service.create_exam(payload)


@router.post("/{exam_id}/start", response_model=StartExamResponse)
def start_exam(exam_id: int, student_id: str = Query(...)):
    return exam_service.start_exam(exam_id, student_id)


@router.post("/{exam_id}/submit", response_model=ExamResultResponse)
def submit_exam(exam_id: int, payload: ExamSubmitRequest):
    return exam_service.submit_exam(exam_id, payload.student_id, payload.answers)