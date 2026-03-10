from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime, timezone
import re


class Question(BaseModel):
    """MongoDB Question document schema."""
    question_text: str
    options: list[str]
    correct_answer: str
    difficulty: float = Field(ge=0.1, le=1.0)
    topic: str
    tags: list[str]
    explanation: str = ""


class AnswerResponse(BaseModel):
    """Schema for a single answer in the session history."""
    question_id: str
    question_text: str
    selected_answer: str
    correct_answer: str
    is_correct: bool
    difficulty: float
    topic: str
    ability_before: float
    ability_after: float


class UserSession(BaseModel):
    """MongoDB UserSession document schema."""
    session_id: str
    clerk_user_id: Optional[str] = None
    student_name: str = "Student"
    current_ability: float = 0.5
    total_questions: int = 0
    correct_answers: int = 0
    responses: list[AnswerResponse] = []
    is_complete: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SubmitAnswerRequest(BaseModel):
    """Request body for submitting an answer."""
    session_id: str
    question_id: str
    selected_answer: str


class StartSessionRequest(BaseModel):
    """Request body for starting a new session."""
    student_name: Optional[str] = "Student"

    @field_validator("student_name")
    @classmethod
    def sanitize_name(cls, v: Optional[str]) -> str:
        if not v or not v.strip():
            return "Student"
        clean = re.sub(r"[<>&\"';]", "", v.strip())
        return clean[:50]


class ResourceLink(BaseModel):
    """A curated resource link enriched by the backend."""
    title: str
    url: str
    type: str
    description: str


class StudyPlanStep(BaseModel):
    """A single step in the LLM-generated study plan."""
    step_number: int
    title: str
    focus_topic: str
    description: str
    resources: str
    estimated_time: str
    resource_links: list[ResourceLink] = []


class StudyPlan(BaseModel):
    """LLM-generated study plan with 3-6 dynamic steps."""
    summary: str
    weak_topics: list[str]
    difficulty_reached: float
    steps: list[StudyPlanStep] = Field(min_length=3, max_length=6)
    encouragement: str
