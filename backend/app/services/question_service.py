"""
Adaptive question selection service.

Selects the next question based on the student's current ability estimate
using Item Response Theory's information-maximizing criterion.
"""

from bson import ObjectId
from app.core.database import questions_collection
from app.services.irt_engine import select_target_difficulty, calculate_information


async def get_next_question(
    current_ability: float,
    answered_ids: list[str]
) -> dict | None:
    """
    Select the next optimal question for the student.
    
    Strategy:
    1. Calculate the target difficulty based on current ability.
    2. Query a window of questions around that difficulty.
    3. Exclude already-answered questions.
    4. Rank by Fisher Information and pick the best.
    """
    target_diff = select_target_difficulty(current_ability)

    # Build exclusion filter
    exclude_oids = [ObjectId(qid) for qid in answered_ids if ObjectId.is_valid(qid)]

    # Query a window of candidate questions around target difficulty
    window = 0.25
    query = {
        "difficulty": {
            "$gte": max(0.1, target_diff - window),
            "$lte": min(1.0, target_diff + window),
        }
    }
    if exclude_oids:
        query["_id"] = {"$nin": exclude_oids}

    candidates = await questions_collection.find(query).to_list(length=50)

    if not candidates:
        # Fallback: get any unanswered question
        fallback_query = {}
        if exclude_oids:
            fallback_query["_id"] = {"$nin": exclude_oids}
        candidates = await questions_collection.find(fallback_query).to_list(length=50)

    if not candidates:
        return None

    # Rank by Fisher Information (most informative question first)
    ranked = sorted(
        candidates,
        key=lambda q: calculate_information(current_ability, q["difficulty"]),
        reverse=True,
    )

    best = ranked[0]
    best["_id"] = str(best["_id"])
    return best
