"""
Shared test fixtures for the adaptive diagnostic engine.
"""

import pytest


@pytest.fixture
def sample_question():
    """A sample question document as it appears in MongoDB."""
    return {
        "_id": "507f1f77bcf86cd799439011",
        "question_text": "What is the value of x if 2x + 5 = 15?",
        "options": ["3", "5", "7", "10"],
        "correct_answer": "5",
        "difficulty": 0.4,
        "topic": "Algebra",
        "tags": ["linear-equations"],
        "explanation": "2x + 5 = 15 -> 2x = 10 -> x = 5",
    }


@pytest.fixture
def sample_session():
    """A sample session document."""
    return {
        "session_id": "test-session-001",
        "clerk_user_id": None,
        "student_name": "Test Student",
        "current_ability": 0.5,
        "total_questions": 0,
        "correct_answers": 0,
        "responses": [],
        "is_complete": False,
    }
