from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field, model_validator

Difficulty = Literal["easy", "medium", "hard"]


class QuestionCreate(BaseModel):
    subject_id: str
    topic: Optional[str] = None
    difficulty: Difficulty
    question_text: str
    options: List[str] = Field(..., min_length=2, max_length=6)
    correct_option: int = Field(..., ge=0)
    marks: int = Field(default=1, gt=0)

    @model_validator(mode="after")
    def validate_correct_option(self):
        if self.correct_option >= len(self.options):
            raise ValueError("correct_option must be a valid index in options")
        return self


class QuestionResponse(BaseModel):
    id: int
    subject_id: str
    topic: Optional[str]
    difficulty: Difficulty
    question_text: str
    options: List[str]
    correct_option: int
    marks: int

class BulkQuestionCreate(BaseModel):
    questions: List[QuestionCreate] = Field(
        ...,
        min_length=1
    )


class BulkQuestionResponse(BaseModel):
    created_count: int
    questions: List[QuestionResponse]

class QuestionStudentView(BaseModel):
    id: int
    display_order: int
    difficulty: Difficulty
    question_text: str
    options: List[str]
    marks: int


class ExamCreate(BaseModel):
    title: str
    subject_id: str
    duration_minutes: int = Field(default=30, gt=0)
    easy_count: int = Field(default=2, ge=0)
    medium_count: int = Field(default=2, ge=0)
    hard_count: int = Field(default=1, ge=0)
    is_published: bool = True


class ExamResponse(BaseModel):
    id: int
    title: str
    subject_id: str
    duration_minutes: int
    easy_count: int
    medium_count: int
    hard_count: int
    is_published: bool


class StartExamResponse(BaseModel):
    attempt_id: int
    exam_id: int
    title: str
    duration_minutes: int
    started_at: str
    questions: List[QuestionStudentView]


class ExamSubmitRequest(BaseModel):
    student_id: str
    answers: Dict[int, int]  # {question_id: selected_option_index}


class ExamResultResponse(BaseModel):
    attempt_id: int
    exam_id: int
    student_id: str
    score: int
    total_marks: int
    breakdown_by_difficulty: Dict[str, Dict[str, int]]