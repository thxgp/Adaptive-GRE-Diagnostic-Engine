"""
Integration tests for the API endpoints.

Uses FastAPI's TestClient with mocked database operations to test
the full request/response cycle without requiring a running MongoDB instance.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import ASGITransport, AsyncClient
from app.main import app


@pytest.fixture
def mock_question():
    """A question document as returned from MongoDB."""
    return {
        "_id": MagicMock(__str__=lambda self: "507f1f77bcf86cd799439011"),
        "question_text": "What is 2x + 3 = 11? Solve for x.",
        "options": ["2", "4", "6", "8"],
        "correct_answer": "4",
        "difficulty": 0.4,
        "topic": "Algebra",
        "tags": ["linear-equations"],
        "explanation": "2x + 3 = 11 -> 2x = 8 -> x = 4",
    }


@pytest.fixture
def mock_session():
    """A session document as returned from MongoDB."""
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


@pytest.mark.asyncio
class TestStartSession:
    """Test POST /api/start-session."""

    @patch("app.routes.api.sessions_collection")
    @patch("app.routes.api.get_next_question")
    async def test_start_session_creates_session(self, mock_get_q, mock_sessions, mock_question):
        mock_sessions.insert_one = AsyncMock()
        mock_get_q.return_value = {**mock_question, "_id": "507f1f77bcf86cd799439011"}

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/start-session",
                json={"student_name": "Alice"},
            )

        assert resp.status_code == 200
        data = resp.json()
        assert "session_id" in data
        assert "question" in data
        assert data["current_ability"] == 0.5

    @patch("app.routes.api.sessions_collection")
    @patch("app.routes.api.get_next_question")
    async def test_start_session_default_name(self, mock_get_q, mock_sessions, mock_question):
        mock_sessions.insert_one = AsyncMock()
        mock_get_q.return_value = {**mock_question, "_id": "507f1f77bcf86cd799439011"}

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post("/api/start-session", json={})

        assert resp.status_code == 200
        assert "session_id" in resp.json()

    @patch("app.routes.api.sessions_collection")
    @patch("app.routes.api.get_next_question")
    async def test_start_session_no_questions_available(self, mock_get_q, mock_sessions):
        mock_sessions.insert_one = AsyncMock()
        mock_get_q.return_value = None

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/start-session",
                json={"student_name": "Alice"},
            )

        assert resp.status_code == 500


@pytest.mark.asyncio
class TestSubmitAnswer:
    """Test POST /api/submit-answer."""

    @patch("app.routes.api.sessions_collection")
    @patch("app.routes.api.questions_collection")
    async def test_submit_correct_answer(self, mock_questions, mock_sessions, mock_session, mock_question):
        mock_sessions.find_one = AsyncMock(return_value=mock_session)
        mock_sessions.update_one = AsyncMock()
        mock_questions.find_one = AsyncMock(return_value=mock_question)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/submit-answer",
                json={
                    "session_id": "test-session-001",
                    "question_id": "507f1f77bcf86cd799439011",
                    "selected_answer": "4",
                },
            )

        assert resp.status_code == 200
        data = resp.json()
        assert data["is_correct"] is True
        assert data["correct_answer"] == "4"
        assert data["ability_after"] > 0.5  # should increase

    @patch("app.routes.api.sessions_collection")
    @patch("app.routes.api.questions_collection")
    async def test_submit_incorrect_answer(self, mock_questions, mock_sessions, mock_session, mock_question):
        mock_sessions.find_one = AsyncMock(return_value=mock_session)
        mock_sessions.update_one = AsyncMock()
        mock_questions.find_one = AsyncMock(return_value=mock_question)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/submit-answer",
                json={
                    "session_id": "test-session-001",
                    "question_id": "507f1f77bcf86cd799439011",
                    "selected_answer": "2",
                },
            )

        assert resp.status_code == 200
        data = resp.json()
        assert data["is_correct"] is False
        assert data["ability_after"] < 0.5  # should decrease

    @patch("app.routes.api.sessions_collection")
    async def test_submit_invalid_session(self, mock_sessions):
        mock_sessions.find_one = AsyncMock(return_value=None)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/submit-answer",
                json={
                    "session_id": "nonexistent",
                    "question_id": "507f1f77bcf86cd799439011",
                    "selected_answer": "A",
                },
            )

        assert resp.status_code == 404

    @patch("app.routes.api.sessions_collection")
    async def test_submit_invalid_objectid(self, mock_sessions):
        mock_sessions.find_one = AsyncMock(return_value={
            "session_id": "test",
            "is_complete": False,
            "total_questions": 0,
            "correct_answers": 0,
            "current_ability": 0.5,
            "responses": [],
        })

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/submit-answer",
                json={
                    "session_id": "test",
                    "question_id": "not-a-valid-objectid",
                    "selected_answer": "A",
                },
            )

        assert resp.status_code == 400


@pytest.mark.asyncio
class TestGetSession:
    """Test GET /api/session/{session_id}."""

    @patch("app.routes.api.sessions_collection")
    async def test_get_existing_session(self, mock_sessions, mock_session):
        mock_sessions.find_one = AsyncMock(return_value={
            **mock_session,
            "_id": MagicMock(__str__=lambda self: "abc123"),
        })

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/api/session/test-session-001")

        assert resp.status_code == 200
        data = resp.json()
        assert data["session_id"] == "test-session-001"
        assert data["current_ability"] == 0.5

    @patch("app.routes.api.sessions_collection")
    async def test_get_nonexistent_session(self, mock_sessions):
        mock_sessions.find_one = AsyncMock(return_value=None)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/api/session/nonexistent")

        assert resp.status_code == 404


@pytest.mark.asyncio
class TestStudyPlan:
    """Test GET /api/study-plan/{session_id}."""

    @patch("app.routes.api.sessions_collection")
    async def test_study_plan_requires_complete_session(self, mock_sessions, mock_session):
        mock_sessions.find_one = AsyncMock(return_value={
            **mock_session,
            "is_complete": False,
        })

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/api/study-plan/test-session-001")

        assert resp.status_code == 400
        assert "not yet complete" in resp.json()["detail"].lower()


@pytest.mark.asyncio
class TestNextQuestion:
    """Test GET /api/next-question/{session_id}."""

    @patch("app.routes.api.get_next_question")
    @patch("app.routes.api.sessions_collection")
    async def test_next_question_returns_question(self, mock_sessions, mock_get_q, mock_session, mock_question):
        mock_sessions.find_one = AsyncMock(return_value=mock_session)
        mock_get_q.return_value = {**mock_question, "_id": "507f1f77bcf86cd799439011"}

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/api/next-question/test-session-001")

        assert resp.status_code == 200
        data = resp.json()
        assert "question" in data
        assert data["question"]["topic"] == "Algebra"

    @patch("app.routes.api.sessions_collection")
    async def test_next_question_completed_session(self, mock_sessions, mock_session):
        mock_sessions.find_one = AsyncMock(return_value={
            **mock_session,
            "is_complete": True,
        })

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/api/next-question/test-session-001")

        assert resp.status_code == 400


@pytest.mark.asyncio
class TestHealthCheck:
    """Test GET /health."""

    async def test_health_check(self):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/health")

        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"


@pytest.mark.asyncio
class TestClearIncompleteSessions:
    """Test DELETE /api/user/sessions/incomplete."""

    @patch("app.routes.api.get_user_id", return_value="clerk_user_123")
    @patch("app.routes.api.sessions_collection")
    async def test_clear_incomplete_sessions(self, mock_sessions, mock_get_user_id):
        mock_result = MagicMock()
        mock_result.deleted_count = 3
        mock_sessions.delete_many = AsyncMock(return_value=mock_result)

        from app.core.auth import get_current_user
        app.dependency_overrides[get_current_user] = lambda: {"sub": "clerk_user_123"}

        try:
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                resp = await client.delete("/api/user/sessions/incomplete")

            assert resp.status_code == 200
            data = resp.json()
            assert data["deleted_count"] == 3
            mock_sessions.delete_many.assert_called_once_with({
                "clerk_user_id": "clerk_user_123",
                "is_complete": False,
            })
        finally:
            app.dependency_overrides.clear()

    @patch("app.routes.api.get_user_id", return_value=None)
    @patch("app.routes.api.sessions_collection")
    async def test_clear_incomplete_no_user_id(self, mock_sessions, mock_get_user_id):
        from app.core.auth import get_current_user
        app.dependency_overrides[get_current_user] = lambda: {"sub": None}

        try:
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                resp = await client.delete("/api/user/sessions/incomplete")

            assert resp.status_code == 401
        finally:
            app.dependency_overrides.clear()


@pytest.mark.asyncio
class TestStudyPlanSuccess:
    """Test GET /api/study-plan/{session_id} with successful generation."""

    @patch("app.routes.api.generate_study_plan")
    @patch("app.routes.api.sessions_collection")
    async def test_study_plan_success(self, mock_sessions, mock_generate):
        mock_sessions.find_one = AsyncMock(return_value={
            "session_id": "complete-session",
            "student_name": "Alice",
            "current_ability": 0.72,
            "is_complete": True,
            "responses": [
                {
                    "question_id": "q1",
                    "question_text": "Test?",
                    "selected_answer": "A",
                    "correct_answer": "A",
                    "is_correct": True,
                    "difficulty": 0.5,
                    "topic": "Algebra",
                    "ability_before": 0.5,
                    "ability_after": 0.6,
                },
            ],
        })
        mock_generate.return_value = {
            "summary": "Strong in Algebra, needs Vocabulary work.",
            "weak_topics": ["Vocabulary"],
            "difficulty_reached": "Medium-High",
            "steps": [
                {
                    "step_number": 1,
                    "title": "Master Vocabulary",
                    "focus_topic": "Vocabulary",
                    "description": "Study root words.",
                    "recommended_resources": ["GRE word lists"],
                    "time_estimate": "2 weeks",
                    "resource_links": [],
                },
                {
                    "step_number": 2,
                    "title": "Practice Reading",
                    "focus_topic": "Reading Comprehension",
                    "description": "Read passages daily.",
                    "recommended_resources": ["Practice tests"],
                    "time_estimate": "1 week",
                    "resource_links": [],
                },
                {
                    "step_number": 3,
                    "title": "Review Algebra",
                    "focus_topic": "Algebra",
                    "description": "Solidify fundamentals.",
                    "recommended_resources": ["Khan Academy"],
                    "time_estimate": "1 week",
                    "resource_links": [],
                },
            ],
            "encouragement": "You're on a great path!",
        }

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/api/study-plan/complete-session")

        assert resp.status_code == 200
        data = resp.json()
        assert "summary" in data
        assert "steps" in data
        assert len(data["steps"]) == 3
        assert data["weak_topics"] == ["Vocabulary"]

    @patch("app.routes.api.sessions_collection")
    async def test_study_plan_session_not_found(self, mock_sessions):
        mock_sessions.find_one = AsyncMock(return_value=None)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/api/study-plan/nonexistent")

        assert resp.status_code == 404

    @patch("app.routes.api.generate_study_plan")
    @patch("app.routes.api.sessions_collection")
    async def test_study_plan_llm_failure_returns_500(self, mock_sessions, mock_generate):
        mock_sessions.find_one = AsyncMock(return_value={
            "session_id": "complete-session",
            "student_name": "Alice",
            "current_ability": 0.72,
            "is_complete": True,
            "responses": [],
        })
        mock_generate.side_effect = Exception("LLM service unavailable")

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/api/study-plan/complete-session")

        assert resp.status_code == 500
        assert "failed to generate" in resp.json()["detail"].lower()


@pytest.mark.asyncio
class TestQuestionStats:
    """Test GET /api/questions/stats."""

    @patch("app.routes.api.questions_collection")
    async def test_question_stats(self, mock_questions):
        mock_agg = MagicMock()
        mock_agg.to_list = AsyncMock(return_value=[
            {"_id": "Algebra", "count": 6, "avg_difficulty": 0.5, "min_difficulty": 0.2, "max_difficulty": 0.9},
            {"_id": "Vocabulary", "count": 6, "avg_difficulty": 0.45, "min_difficulty": 0.15, "max_difficulty": 0.85},
        ])
        mock_questions.aggregate = MagicMock(return_value=mock_agg)
        mock_questions.count_documents = AsyncMock(return_value=25)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/api/questions/stats")

        assert resp.status_code == 200
        data = resp.json()
        assert data["total_questions"] == 25
        assert len(data["by_topic"]) == 2
        assert data["by_topic"][0]["_id"] == "Algebra"


@pytest.mark.asyncio
class TestUserHistory:
    """Test GET /api/user/history."""

    @patch("app.routes.api.get_user_id", return_value="clerk_user_123")
    @patch("app.routes.api.sessions_collection")
    async def test_user_history_returns_sessions(self, mock_sessions, mock_get_user_id):
        mock_cursor = MagicMock()
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.to_list = AsyncMock(return_value=[
            {
                "session_id": "sess-1",
                "student_name": "Alice",
                "total_questions": 10,
                "correct_answers": 7,
                "current_ability": 0.75,
                "is_complete": True,
                "created_at": "2025-01-15T10:00:00Z",
            },
            {
                "session_id": "sess-2",
                "student_name": "Alice",
                "total_questions": 5,
                "correct_answers": 3,
                "current_ability": 0.55,
                "is_complete": False,
                "created_at": "2025-01-14T09:00:00Z",
            },
        ])
        mock_sessions.find = MagicMock(return_value=mock_cursor)

        from app.core.auth import get_current_user
        app.dependency_overrides[get_current_user] = lambda: {"sub": "clerk_user_123"}

        try:
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                resp = await client.get("/api/user/history")

            assert resp.status_code == 200
            data = resp.json()
            assert data["total"] == 2
            assert len(data["sessions"]) == 2
            assert data["sessions"][0]["session_id"] == "sess-1"
            assert data["sessions"][0]["final_ability"] == 0.75
            assert data["sessions"][1]["is_complete"] is False
        finally:
            app.dependency_overrides.clear()

    @patch("app.routes.api.get_user_id", return_value=None)
    @patch("app.routes.api.sessions_collection")
    async def test_user_history_no_user_id(self, mock_sessions, mock_get_user_id):
        from app.core.auth import get_current_user
        app.dependency_overrides[get_current_user] = lambda: {"sub": None}

        try:
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                resp = await client.get("/api/user/history")

            assert resp.status_code == 401
        finally:
            app.dependency_overrides.clear()


@pytest.mark.asyncio
class TestUserMe:
    """Test GET /api/user/me."""

    async def test_user_me_returns_user_info(self):
        from app.core.auth import get_current_user
        app.dependency_overrides[get_current_user] = lambda: {
            "sub": "clerk_user_456",
            "email": "alice@example.com",
            "name": "Alice",
        }

        try:
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                resp = await client.get("/api/user/me")

            assert resp.status_code == 200
            data = resp.json()
            assert data["user_id"] == "clerk_user_456"
            assert data["email"] == "alice@example.com"
            assert data["name"] == "Alice"
        finally:
            app.dependency_overrides.clear()

    async def test_user_me_without_auth(self):
        app.dependency_overrides.clear()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/api/user/me")

        # Without valid auth, should get 401 or 403
        assert resp.status_code in (401, 403)
