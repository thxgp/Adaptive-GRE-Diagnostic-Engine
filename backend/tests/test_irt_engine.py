"""
Tests for the IRT (Item Response Theory) engine.

Validates the mathematical correctness of the adaptive algorithm:
- 1PL logistic probability model
- Ability estimation with decaying step size
- Fisher Information-based item selection
"""

import pytest
import math
from app.services.irt_engine import (
    probability_correct,
    update_ability,
    select_target_difficulty,
    calculate_information,
    DISCRIMINATION,
    BASE_STEP_SIZE,
    MIN_ABILITY,
    MAX_ABILITY,
)


class TestProbabilityCorrect:
    """Test the 1PL logistic model P(correct | theta, b)."""

    def test_equal_ability_difficulty_gives_50_percent(self):
        """When ability == difficulty, P should be exactly 0.5."""
        assert probability_correct(0.5, 0.5) == pytest.approx(0.5)

    def test_high_ability_easy_question(self):
        """High ability on easy question -> high probability."""
        p = probability_correct(0.9, 0.2)
        assert p > 0.9

    def test_low_ability_hard_question(self):
        """Low ability on hard question -> low probability."""
        p = probability_correct(0.2, 0.9)
        assert p < 0.1

    def test_probability_bounded_0_1(self):
        """Output must always be in (0, 1)."""
        for theta in [0.0, 0.05, 0.5, 0.95, 1.0]:
            for b in [0.0, 0.1, 0.5, 0.9, 1.0]:
                p = probability_correct(theta, b)
                assert 0 < p < 1, f"P({theta}, {b}) = {p} out of bounds"

    def test_monotonically_increasing_with_ability(self):
        """P should increase as ability increases (difficulty fixed)."""
        prev = 0.0
        for theta in [0.1, 0.3, 0.5, 0.7, 0.9]:
            p = probability_correct(theta, 0.5)
            assert p > prev
            prev = p

    def test_symmetry_around_midpoint(self):
        """P(0.5+d, 0.5) + P(0.5-d, 0.5) should equal 1.0 (logistic symmetry)."""
        for d in [0.1, 0.2, 0.3]:
            p_above = probability_correct(0.5 + d, 0.5)
            p_below = probability_correct(0.5 - d, 0.5)
            assert p_above + p_below == pytest.approx(1.0, abs=1e-10)

    def test_extreme_values_no_overflow(self):
        """Extreme inputs should not cause math overflow."""
        p1 = probability_correct(0.0, 1.0)
        p2 = probability_correct(1.0, 0.0)
        assert 0 < p1 < 1
        assert 0 < p2 < 1
        assert math.isfinite(p1)
        assert math.isfinite(p2)


class TestUpdateAbility:
    """Test the ability estimation update rule."""

    def test_correct_answer_increases_ability(self):
        """Getting a correct answer should increase ability estimate."""
        new = update_ability(0.5, 0.5, True, 1)
        assert new > 0.5

    def test_incorrect_answer_decreases_ability(self):
        """Getting an incorrect answer should decrease ability estimate."""
        new = update_ability(0.5, 0.5, False, 1)
        assert new < 0.5

    def test_step_size_decays_with_question_number(self):
        """Later questions should produce smaller ability changes (convergence)."""
        delta_early = abs(update_ability(0.5, 0.5, True, 1) - 0.5)
        delta_late = abs(update_ability(0.5, 0.5, True, 10) - 0.5)
        assert delta_early > delta_late

    def test_ability_never_below_minimum(self):
        """Ability should never drop below MIN_ABILITY."""
        ability = MIN_ABILITY
        for i in range(1, 20):
            ability = update_ability(ability, 0.9, False, i)
        assert ability >= MIN_ABILITY

    def test_ability_never_above_maximum(self):
        """Ability should never exceed MAX_ABILITY."""
        ability = MAX_ABILITY
        for i in range(1, 20):
            ability = update_ability(ability, 0.1, True, i)
        assert ability <= MAX_ABILITY

    def test_harder_correct_answer_bigger_gain(self):
        """Correctly answering a harder question should give a bigger ability boost."""
        gain_easy = update_ability(0.5, 0.3, True, 1) - 0.5
        gain_hard = update_ability(0.5, 0.7, True, 1) - 0.5
        assert gain_hard > gain_easy

    def test_convergence_over_many_questions(self):
        """Ability estimate should stabilize with many questions."""
        ability = 0.5
        deltas = []
        for i in range(1, 15):
            new = update_ability(ability, 0.6, i % 3 != 0, i)
            deltas.append(abs(new - ability))
            ability = new
        # Last 3 deltas should be smaller than first 3
        assert sum(deltas[-3:]) < sum(deltas[:3])


class TestSelectTargetDifficulty:
    """Test the adaptive difficulty targeting."""

    def test_slight_upward_bias(self):
        """Target difficulty should be slightly above current ability."""
        target = select_target_difficulty(0.5)
        assert target > 0.5
        assert target == pytest.approx(0.52, abs=0.01)

    def test_clamped_at_upper_bound(self):
        """Should not exceed 1.0."""
        target = select_target_difficulty(0.99)
        assert target <= 1.0

    def test_clamped_at_lower_bound(self):
        """Should not go below 0.1."""
        target = select_target_difficulty(0.05)
        assert target >= 0.1

    def test_returns_float(self):
        target = select_target_difficulty(0.5)
        assert isinstance(target, float)


class TestCalculateInformation:
    """Test Fisher Information calculation I = a^2 * P * (1-P)."""

    def test_maximum_information_at_ability_equals_difficulty(self):
        """Fisher Info is maximized when ability == difficulty (P=0.5)."""
        info_matched = calculate_information(0.5, 0.5)
        info_mismatched = calculate_information(0.5, 0.8)
        assert info_matched > info_mismatched

    def test_information_always_positive(self):
        """Fisher Information must be > 0."""
        for theta in [0.1, 0.3, 0.5, 0.7, 0.9]:
            for b in [0.1, 0.3, 0.5, 0.7, 0.9]:
                info = calculate_information(theta, b)
                assert info > 0

    def test_information_symmetric(self):
        """I(theta, b) should equal I(b, theta) due to P*(1-P) symmetry."""
        i1 = calculate_information(0.3, 0.7)
        i2 = calculate_information(0.7, 0.3)
        assert i1 == pytest.approx(i2, abs=1e-10)

    def test_maximum_value(self):
        """At P=0.5, I = a^2 * 0.25."""
        info = calculate_information(0.5, 0.5)
        expected = DISCRIMINATION**2 * 0.25
        assert info == pytest.approx(expected, abs=1e-10)
