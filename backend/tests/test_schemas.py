"""
Tests for Pydantic schema validation.

Validates input sanitization, field constraints, and data integrity.
"""

import pytest
from pydantic import ValidationError
from app.models.schemas import (
    Question,
    StartSessionRequest,
    StudyPlan,
    StudyPlanStep,
    ResourceLink,
    AnswerResponse,
    SubmitAnswerRequest,
)


class TestQuestionSchema:
    """Test Question model validation."""

    def test_valid_question(self):
        q = Question(
            question_text="What is 2+2?",
            options=["1", "2", "3", "4"],
            correct_answer="4",
            difficulty=0.5,
            topic="Algebra",
            tags=["arithmetic"],
        )
        assert q.difficulty == 0.5

    def test_difficulty_too_low(self):
        with pytest.raises(ValidationError):
            Question(
                question_text="Q",
                options=["A"],
                correct_answer="A",
                difficulty=0.05,
                topic="T",
                tags=[],
            )

    def test_difficulty_too_high(self):
        with pytest.raises(ValidationError):
            Question(
                question_text="Q",
                options=["A"],
                correct_answer="A",
                difficulty=1.5,
                topic="T",
                tags=[],
            )

    def test_difficulty_boundary_valid(self):
        """Boundary values 0.1 and 1.0 should be accepted."""
        q_low = Question(
            question_text="Q", options=["A"], correct_answer="A",
            difficulty=0.1, topic="T", tags=[],
        )
        q_high = Question(
            question_text="Q", options=["A"], correct_answer="A",
            difficulty=1.0, topic="T", tags=[],
        )
        assert q_low.difficulty == 0.1
        assert q_high.difficulty == 1.0


class TestStartSessionRequest:
    """Test session request with name sanitization."""

    def test_default_name(self):
        req = StartSessionRequest()
        assert req.student_name == "Student"

    def test_custom_name(self):
        req = StartSessionRequest(student_name="Alice")
        assert req.student_name == "Alice"

    def test_empty_name_defaults(self):
        req = StartSessionRequest(student_name="")
        assert req.student_name == "Student"

    def test_whitespace_name_defaults(self):
        req = StartSessionRequest(student_name="   ")
        assert req.student_name == "Student"

    def test_xss_sanitization(self):
        """HTML/script injection should be stripped."""
        req = StartSessionRequest(student_name='<script>alert("xss")</script>')
        name = req.student_name or ""
        assert "<" not in name
        assert ">" not in name
        assert "script" in name  # text content preserved

    def test_sql_injection_sanitization(self):
        """SQL injection characters should be stripped."""
        req = StartSessionRequest(student_name="Robert'; DROP TABLE users;--")
        name = req.student_name or ""
        assert "'" not in name
        assert ";" not in name

    def test_name_truncation(self):
        """Names longer than 50 chars should be truncated."""
        long_name = "A" * 100
        req = StartSessionRequest(student_name=long_name)
        assert len(req.student_name or "") == 50

    def test_name_trimmed(self):
        req = StartSessionRequest(student_name="  Alice  ")
        assert req.student_name == "Alice"


class TestResourceLink:
    """Test ResourceLink model."""

    def test_valid_resource_link(self):
        link = ResourceLink(
            title="Khan Academy - Algebra",
            url="https://www.khanacademy.org/math/algebra",
            type="Video Lessons",
            description="Free video lessons covering linear equations.",
        )
        assert link.title == "Khan Academy - Algebra"
        assert link.url.startswith("https://")

    def test_missing_url(self):
        with pytest.raises(ValidationError):
            ResourceLink(
                title="Khan Academy",
                type="Video",
                description="Test",
            )


class TestStudyPlanStep:
    """Test StudyPlanStep model."""

    def test_valid_step(self):
        step = StudyPlanStep(
            step_number=1,
            title="Review Algebra",
            focus_topic="Algebra",
            description="Focus on linear equations.",
            resources="Khan Academy Algebra course",
            estimated_time="2 hours",
        )
        assert step.step_number == 1
        assert step.resource_links == []

    def test_step_with_resource_links(self):
        link = ResourceLink(
            title="Khan Academy", url="https://khanacademy.org",
            type="Video", description="Algebra lessons",
        )
        step = StudyPlanStep(
            step_number=1, title="Review", focus_topic="Algebra",
            description="Desc", resources="Khan Academy",
            estimated_time="2h", resource_links=[link],
        )
        assert len(step.resource_links) == 1
        assert step.resource_links[0].title == "Khan Academy"

    def test_missing_required_field(self):
        with pytest.raises(ValidationError):
            StudyPlanStep(
                step_number=1,
                title="Review Algebra",
                # missing focus_topic, description, resources, estimated_time
            )


class TestStudyPlan:
    """Test StudyPlan model with nested StudyPlanStep validation."""

    def test_valid_plan(self):
        plan = StudyPlan(
            summary="Focus on weak areas.",
            weak_topics=["Algebra", "Vocabulary"],
            difficulty_reached=0.65,
            steps=[
                StudyPlanStep(
                    step_number=i, title=f"Step {i}", focus_topic="Algebra",
                    description="Review basics", resources="Textbook Ch.1",
                    estimated_time="1 hour",
                )
                for i in range(1, 4)
            ],
            encouragement="Keep going!",
        )
        assert len(plan.steps) == 3
        assert isinstance(plan.steps[0], StudyPlanStep)

    def test_rejects_dict_steps_without_required_fields(self):
        """Steps must conform to StudyPlanStep schema, not arbitrary dicts."""
        with pytest.raises(ValidationError):
            StudyPlan(
                summary="Test",
                weak_topics=[],
                difficulty_reached=0.5,
                steps=[{"random_key": "random_value"}],
                encouragement="Test",
            )

    def test_rejects_too_few_steps(self):
        """Must have at least 3 steps."""
        step = StudyPlanStep(
            step_number=1, title="Step", focus_topic="Algebra",
            description="Desc", resources="Res", estimated_time="1h",
        )
        with pytest.raises(ValidationError):
            StudyPlan(
                summary="Test", weak_topics=[], difficulty_reached=0.5,
                steps=[step], encouragement="Test",
            )

    def test_rejects_too_many_steps(self):
        """Must have at most 6 steps."""
        steps = [
            StudyPlanStep(
                step_number=i, title=f"Step {i}", focus_topic="Algebra",
                description="Desc", resources="Res", estimated_time="1h",
            )
            for i in range(1, 9)
        ]
        with pytest.raises(ValidationError):
            StudyPlan(
                summary="Test", weak_topics=[], difficulty_reached=0.5,
                steps=steps, encouragement="Test",
            )


class TestSubmitAnswerRequest:
    """Test answer submission validation."""

    def test_valid_submission(self):
        req = SubmitAnswerRequest(
            session_id="abc-123",
            question_id="507f1f77bcf86cd799439011",
            selected_answer="A",
        )
        assert req.selected_answer == "A"

    def test_missing_session_id(self):
        with pytest.raises(ValidationError):
            SubmitAnswerRequest(
                question_id="507f1f77bcf86cd799439011",
                selected_answer="A",
            )
