"""
Item Response Theory (IRT) - 1-Parameter Logistic Model (1PL / Rasch Model)

The probability of a correct response is modeled as:
    P(correct | ability, difficulty) = 1 / (1 + exp(-a * (ability - difficulty)))

Where:
    - ability (theta): Student's estimated proficiency level (0.0 to 1.0)
    - difficulty (b): Question's difficulty parameter (0.1 to 1.0)
    - a: Discrimination parameter (fixed at 4.0 for steeper logistic curve)

Ability Update Rule (Maximum Likelihood-like step):
    After each response, ability is updated using:
        theta_new = theta_old + step_size * (is_correct - P(correct))
    
    The step_size decreases as more questions are answered (simulating
    convergence of the ability estimate):
        step_size = base_step / sqrt(question_number)
"""

import math

DISCRIMINATION = 4.0
BASE_STEP_SIZE = 0.35
MIN_ABILITY = 0.05
MAX_ABILITY = 0.95


def probability_correct(ability: float, difficulty: float) -> float:
    """
    1PL IRT model: probability of correct response.
    
    Uses logistic function: P = 1 / (1 + exp(-a * (theta - b)))
    """
    exponent = DISCRIMINATION * (ability - difficulty)
    exponent = max(-10, min(10, exponent))  # clamp to avoid overflow
    return 1.0 / (1.0 + math.exp(-exponent))


def update_ability(
    current_ability: float,
    difficulty: float,
    is_correct: bool,
    question_number: int
) -> float:
    """
    Update student ability estimate after a response.
    
    Uses a step-size that shrinks with more observations,
    pushing the estimate toward the MLE of ability.
    """
    p_correct = probability_correct(current_ability, difficulty)
    response = 1.0 if is_correct else 0.0

    # Adaptive step size: decreases as we gather more data
    step_size = BASE_STEP_SIZE / math.sqrt(question_number)

    # Update: move ability toward where the evidence points
    new_ability = current_ability + step_size * (response - p_correct)

    # Clamp to valid range
    return max(MIN_ABILITY, min(MAX_ABILITY, new_ability))


def select_target_difficulty(ability: float) -> float:
    """
    Select the ideal difficulty for the next question.
    
    In IRT, the most informative question is one where
    difficulty approximately equals the student's ability level.
    We target slightly above for a productive challenge.
    """
    target = ability + 0.02  # slight upward bias for challenge
    return max(0.1, min(1.0, target))


def calculate_information(ability: float, difficulty: float) -> float:
    """
    Fisher Information for the 1PL model.
    
    I(theta) = a^2 * P(theta) * (1 - P(theta))
    
    Higher information = more useful question for estimating ability.
    """
    p = probability_correct(ability, difficulty)
    return DISCRIMINATION ** 2 * p * (1.0 - p)
