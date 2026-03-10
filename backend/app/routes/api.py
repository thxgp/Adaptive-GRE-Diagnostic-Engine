"""
API routes for the adaptive diagnostic engine.
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId

from app.core.database import questions_collection, sessions_collection
from app.core.auth import get_optional_user, get_current_user, get_user_id
from app.models.schemas import (
    SubmitAnswerRequest,
    StartSessionRequest,
    AnswerResponse,
)
from app.services.irt_engine import update_ability
from app.services.question_service import get_next_question
from app.services.llm_service import generate_study_plan

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Adaptive Testing"])

MAX_QUESTIONS = 10


@router.post("/start-session")
async def start_session(
    request: StartSessionRequest,
    user: Optional[dict] = Depends(get_optional_user)
):
    """
    Start a new adaptive testing session.
    Creates a UserSession document and returns the first question.
    Supports both authenticated and anonymous users.
    """
    session_id = str(uuid.uuid4())
    clerk_user_id = get_user_id(user) if user else None
    
    session = {
        "session_id": session_id,
        "clerk_user_id": clerk_user_id,
        "student_name": request.student_name or "Student",
        "current_ability": 0.5,
        "total_questions": 0,
        "correct_answers": 0,
        "responses": [],
        "is_complete": False,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
    await sessions_collection.insert_one(session)
    logger.info("Session %s started (user=%s, name=%s)", session_id, clerk_user_id or "guest", request.student_name)

    # Get first question at baseline difficulty 0.5
    question = await get_next_question(0.5, [])
    if not question:
        raise HTTPException(status_code=500, detail="No questions available in database")

    return {
        "session_id": session_id,
        "question": {
            "id": question["_id"],
            "question_text": question["question_text"],
            "options": question["options"],
            "difficulty": question["difficulty"],
            "topic": question["topic"],
        },
        "question_number": 1,
        "total_questions": MAX_QUESTIONS,
        "current_ability": 0.5,
    }


@router.get("/next-question/{session_id}")
async def next_question(session_id: str):
    """
    Get the next adaptively-selected question for the session.
    """
    session = await sessions_collection.find_one({"session_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session["is_complete"]:
        raise HTTPException(status_code=400, detail="Session is already complete")

    answered_ids = [r["question_id"] for r in session["responses"]]
    question = await get_next_question(session["current_ability"], answered_ids)

    if not question:
        raise HTTPException(status_code=404, detail="No more questions available")

    return {
        "question": {
            "id": question["_id"],
            "question_text": question["question_text"],
            "options": question["options"],
            "difficulty": question["difficulty"],
            "topic": question["topic"],
        },
        "question_number": session["total_questions"] + 1,
        "total_questions": MAX_QUESTIONS,
        "current_ability": session["current_ability"],
    }


@router.post("/submit-answer")
async def submit_answer(request: SubmitAnswerRequest):
    """
    Submit an answer and get the updated ability score.
    Returns correctness, explanation, and whether the test is complete.
    """
    session = await sessions_collection.find_one({"session_id": request.session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session["is_complete"]:
        raise HTTPException(status_code=400, detail="Session is already complete")

    # Fetch the question
    if not ObjectId.is_valid(request.question_id):
        raise HTTPException(status_code=400, detail="Invalid question ID")

    question = await questions_collection.find_one({"_id": ObjectId(request.question_id)})
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Check correctness
    is_correct = request.selected_answer == question["correct_answer"]
    question_number = session["total_questions"] + 1

    # IRT ability update
    old_ability = session["current_ability"]
    new_ability = update_ability(
        current_ability=old_ability,
        difficulty=question["difficulty"],
        is_correct=is_correct,
        question_number=question_number,
    )

    # Build response record
    answer_record = {
        "question_id": request.question_id,
        "question_text": question["question_text"],
        "selected_answer": request.selected_answer,
        "correct_answer": question["correct_answer"],
        "is_correct": is_correct,
        "difficulty": question["difficulty"],
        "topic": question["topic"],
        "ability_before": old_ability,
        "ability_after": new_ability,
    }

    is_complete = question_number >= MAX_QUESTIONS

    # Update session in MongoDB
    await sessions_collection.update_one(
        {"session_id": request.session_id},
        {
            "$set": {
                "current_ability": new_ability,
                "total_questions": question_number,
                "correct_answers": session["correct_answers"] + (1 if is_correct else 0),
                "is_complete": is_complete,
                "updated_at": datetime.now(timezone.utc),
            },
            "$push": {"responses": answer_record},
        },
    )
    logger.info(
        "Q%d [%s] correct=%s ability=%.4f->%.4f diff=%.2f",
        question_number, request.session_id[:8], is_correct, old_ability, new_ability, question["difficulty"],
    )

    result = {
        "is_correct": is_correct,
        "correct_answer": question["correct_answer"],
        "explanation": question.get("explanation", ""),
        "ability_before": round(old_ability, 4),
        "ability_after": round(new_ability, 4),
        "question_number": question_number,
        "is_complete": is_complete,
        "difficulty": question["difficulty"],
        "topic": question["topic"],
    }

    return result


@router.get("/session/{session_id}")
async def get_session(session_id: str):
    """Get full session details including all responses."""
    session = await sessions_collection.find_one({"session_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    session["_id"] = str(session["_id"])
    return session


@router.get("/study-plan/{session_id}")
async def get_study_plan(session_id: str):
    """
    Generate a personalized study plan using LLM after test completion.
    """
    session = await sessions_collection.find_one({"session_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if not session["is_complete"]:
        raise HTTPException(
            status_code=400,
            detail="Test not yet complete. Answer all questions first."
        )

    # Convert response dicts to AnswerResponse objects
    responses = [AnswerResponse(**r) for r in session["responses"]]

    try:
        plan = await generate_study_plan(
            student_name=session["student_name"],
            responses=responses,
            final_ability=session["current_ability"],
        )
    except Exception as e:
        logger.error("Study plan generation failed for session %s: %s", session_id, e)
        raise HTTPException(status_code=500, detail="Failed to generate study plan. Please try again.")

    return plan


@router.get("/questions/stats")
async def question_stats():
    """Get statistics about the question bank."""
    pipeline = [
        {
            "$group": {
                "_id": "$topic",
                "count": {"$sum": 1},
                "avg_difficulty": {"$avg": "$difficulty"},
                "min_difficulty": {"$min": "$difficulty"},
                "max_difficulty": {"$max": "$difficulty"},
            }
        },
        {"$sort": {"_id": 1}},
    ]
    stats = await questions_collection.aggregate(pipeline).to_list(length=100)
    total = await questions_collection.count_documents({})
    return {"total_questions": total, "by_topic": stats}


@router.get("/user/history")
async def get_user_history(user: dict = Depends(get_current_user)):
    """
    Get all test sessions for the authenticated user.
    Requires authentication.
    """
    clerk_user_id = get_user_id(user)
    if not clerk_user_id:
        raise HTTPException(status_code=401, detail="User ID not found in token")
    
    cursor = sessions_collection.find(
        {"clerk_user_id": clerk_user_id},
        {"_id": 0}  # Exclude MongoDB _id
    ).sort("created_at", -1)  # Most recent first
    
    sessions = await cursor.to_list(length=50)
    
    # Summarize each session
    history = []
    for s in sessions:
        history.append({
            "session_id": s["session_id"],
            "student_name": s.get("student_name", "Student"),
            "total_questions": s.get("total_questions", 0),
            "correct_answers": s.get("correct_answers", 0),
            "final_ability": s.get("current_ability", 0.5),
            "is_complete": s.get("is_complete", False),
            "created_at": s.get("created_at"),
        })
    
    return {"sessions": history, "total": len(history)}


@router.delete("/user/sessions/incomplete")
async def clear_incomplete_sessions(user: dict = Depends(get_current_user)):
    clerk_user_id = get_user_id(user)
    if not clerk_user_id:
        raise HTTPException(status_code=401, detail="User ID not found in token")

    result = await sessions_collection.delete_many({
        "clerk_user_id": clerk_user_id,
        "is_complete": False,
    })

    logger.info("Cleared %d incomplete sessions for user %s", result.deleted_count, clerk_user_id)
    return {"deleted_count": result.deleted_count}


@router.get("/user/me")
async def get_current_user_info(user: dict = Depends(get_current_user)):
    """
    Get current user info from Clerk token.
    Returns user ID and any claims in the token.
    """
    return {
        "user_id": get_user_id(user),
        "email": user.get("email"),
        "name": user.get("name"),
    }
