"""
LLM integration service using OpenRouter.

Generates personalized study plans based on student performance data.
Uses pre-aggregated analytics to minimize prompt tokens while maximizing
output quality. Includes structured retry on parse failure.
"""

import json
import logging
from openai import AsyncOpenAI
from app.core.config import get_settings
from app.models.schemas import AnswerResponse, StudyPlan
from app.services.resource_map import get_resources_for_topic

logger = logging.getLogger(__name__)

settings = get_settings()

llm_client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=settings.openrouter_api_key,
)

STUDY_PLAN_SCHEMA = {
    "summary": "string (2-3 sentence assessment)",
    "weak_topics": ["topic1", "..."],
    "difficulty_reached": 0.0,
    "steps": [
        {
            "step_number": 1,
            "title": "string",
            "focus_topic": "string",
            "description": "string (2-3 sentences, concrete actions)",
            "resources": "string (specific GRE resources)",
            "estimated_time": "string (e.g. 2-3 hours)",
        }
    ],
    "encouragement": "string (brief motivational close)",
}


def _aggregate_performance(responses: list[AnswerResponse]) -> dict:
    """Pre-aggregate response data into compact analytics for the prompt."""
    topic_stats: dict[str, dict] = {}
    for r in responses:
        if r.topic not in topic_stats:
            topic_stats[r.topic] = {
                "correct": 0,
                "total": 0,
                "difficulties": [],
                "ability_start": r.ability_before,
                "ability_end": r.ability_after,
            }
        s = topic_stats[r.topic]
        s["total"] += 1
        s["difficulties"].append(r.difficulty)
        s["ability_end"] = r.ability_after
        if r.is_correct:
            s["correct"] += 1

    topics = []
    weak_topics = []
    for topic, s in topic_stats.items():
        accuracy = s["correct"] / s["total"]
        avg_diff = sum(s["difficulties"]) / len(s["difficulties"])
        trend = s["ability_end"] - s["ability_start"]
        topics.append({
            "topic": topic,
            "accuracy": f"{accuracy:.0%}",
            "score": f"{s['correct']}/{s['total']}",
            "avg_difficulty": round(avg_diff, 2),
            "trend": "improving" if trend > 0.02 else "declining" if trend < -0.02 else "stable",
        })
        if accuracy < 0.6:
            weak_topics.append(topic)

    total_correct = sum(1 for r in responses if r.is_correct)
    return {
        "topics": topics,
        "weak_topics": weak_topics,
        "total_correct": total_correct,
        "total_questions": len(responses),
    }


def _build_prompt(student_name: str, final_ability: float, analytics: dict) -> str:
    """Build a token-efficient prompt with pre-aggregated data."""
    n_weak = len(analytics["weak_topics"])
    step_count = min(3 + n_weak, 6)

    topic_lines = "\n".join(
        f"  - {t['topic']}: {t['score']} ({t['accuracy']}), "
        f"avg_diff={t['avg_difficulty']}, trend={t['trend']}"
        for t in analytics["topics"]
    )

    return f"""Analyze this GRE student's adaptive test results and create a personalized study plan.

STUDENT: {student_name}
ABILITY: {final_ability:.3f}/1.0
SCORE: {analytics['total_correct']}/{analytics['total_questions']} ({analytics['total_correct']/analytics['total_questions']:.0%})
WEAK AREAS: {', '.join(analytics['weak_topics']) or 'None'}

TOPIC BREAKDOWN:
{topic_lines}

TASK: Generate a {step_count}-step study plan. Each step must:
- Target a specific weakness with concrete activities (not vague advice)
- Reference specific GRE prep resources (Manhattan Prep, ETS Official, Magoosh, Khan Academy, etc.)
- Include measurable goals

OUTPUT: Return ONLY valid JSON matching this schema (no markdown, no commentary):
{json.dumps(STUDY_PLAN_SCHEMA, indent=2)}

Requirements:
- "steps" array must have exactly {step_count} items
- "difficulty_reached" must be {final_ability:.3f}
- "weak_topics" must be {json.dumps(analytics['weak_topics'])}
- No extra keys beyond those shown in the schema"""


async def generate_study_plan(
    student_name: str,
    responses: list[AnswerResponse],
    final_ability: float,
) -> dict:
    """Generate a personalized study plan via LLM with structured retry."""
    analytics = _aggregate_performance(responses)
    prompt = _build_prompt(student_name, final_ability, analytics)

    for attempt in range(2):
        try:
            response = await llm_client.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert GRE tutor. "
                            "Respond with valid JSON only. "
                            "No markdown, no code fences, no commentary."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                max_tokens=1000,
            )

            raw = (response.choices[0].message.content or "").strip()
            if not raw:
                raise ValueError("Empty LLM response")

            # Strip code fences if present
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()

            plan_data = json.loads(raw)
            validated = StudyPlan.model_validate(plan_data)
            logger.info(
                "Study plan generated for %s (ability: %.3f, steps: %d, attempt: %d)",
                student_name, final_ability, len(validated.steps), attempt + 1,
            )
            return _enrich_with_links(validated.model_dump())

        except json.JSONDecodeError as e:
            logger.warning("LLM JSON parse failed (attempt %d): %s", attempt + 1, e)
            if attempt == 0:
                # Retry with repair instruction
                prompt = (
                    "Your previous response was not valid JSON. "
                    "Return the study plan as valid JSON only. "
                    "No markdown, no code fences. Match this exact schema:\n"
                    f"{json.dumps(STUDY_PLAN_SCHEMA, indent=2)}"
                )
                continue
        except Exception as e:
            logger.error("LLM study plan failed (attempt %d): %s", attempt + 1, e)
            if attempt == 0:
                continue

    # Fallback plan
    return _enrich_with_links(_build_fallback_plan(student_name, final_ability, analytics))


def _enrich_with_links(plan: dict) -> dict:
    """Inject curated resource links into each step based on focus_topic."""
    for step in plan.get("steps", []):
        topic = step.get("focus_topic", "General")
        step["resource_links"] = get_resources_for_topic(topic, limit=3)
    return plan


def _build_fallback_plan(student_name: str, final_ability: float, analytics: dict) -> dict:
    """Deterministic fallback when LLM is unavailable."""
    weak = analytics["weak_topics"]
    total = analytics["total_correct"]
    total_q = analytics["total_questions"]

    steps = [
        {
            "step_number": 1,
            "title": "Review Fundamentals",
            "focus_topic": weak[0] if weak else "General",
            "description": (
                "Review core concepts in your weakest area. "
                "Focus on understanding patterns rather than memorization."
            ),
            "resources": "GRE Official Guide, Khan Academy",
            "estimated_time": "2-3 hours",
        },
        {
            "step_number": 2,
            "title": "Targeted Practice",
            "focus_topic": weak[1] if len(weak) > 1 else "Mixed Topics",
            "description": (
                "Practice problems at progressively harder difficulties. "
                "Start at 0.3 difficulty and work up to 0.7."
            ),
            "resources": "Manhattan Prep 5lb Book, Magoosh GRE",
            "estimated_time": "3-4 hours",
        },
        {
            "step_number": 3,
            "title": "Timed Simulation",
            "focus_topic": "Test Strategy",
            "description": (
                "Take a full timed practice section. "
                "Focus on time management and accuracy balance."
            ),
            "resources": "ETS PowerPrep, GRE Practice Tests",
            "estimated_time": "2 hours",
        },
    ]

    return {
        "summary": (
            f"Based on your test performance ({total}/{total_q}), "
            f"your ability score settled at {final_ability:.2f}. "
            f"Focus on: {', '.join(weak) if weak else 'all topics equally'}."
        ),
        "weak_topics": weak,
        "difficulty_reached": final_ability,
        "steps": steps,
        "encouragement": "Keep pushing forward! Consistent practice is the key to GRE success.",
    }
