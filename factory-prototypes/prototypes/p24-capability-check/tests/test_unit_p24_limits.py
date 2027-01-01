"""Unit tests for p24.limits (exact binomial confidence limits)."""

from __future__ import annotations

import math

import pytest

from p24.limits import lower, upper

pytestmark = pytest.mark.unit

# Significance level shared by all the known-value cases.
_ALPHA = 0.05

# upper(0, n) = 1 - alpha ** (1 / n); lower(n, n) = alpha ** (1 / n).
_ZERO_SUCCESS_UPPER_N20 = 1.0 - _ALPHA ** (1 / 20)
_ZERO_SUCCESS_UPPER_N119 = 1.0 - _ALPHA ** (1 / 119)
_ALL_SUCCESS_LOWER_N = _ALPHA ** (1 / 20)

# Reference values for the two non-degenerate cases.
_UPPER_1_OF_10 = 0.394163
_UPPER_2_OF_20 = 0.282619
_REFERENCE_TOLERANCE = 1e-5

# Confidence levels used to check that limits widen with confidence.
_LOW_CONFIDENCE = 0.5
_HIGH_CONFIDENCE = 0.99

_ACCURACY = 1e-9


class TestKnownValues:
    def test_upper_zero_successes_n20(self):
        assert upper(0, 20) == pytest.approx(_ZERO_SUCCESS_UPPER_N20, abs=_ACCURACY)

    def test_upper_zero_successes_n119(self):
        assert upper(0, 119) == pytest.approx(
            _ZERO_SUCCESS_UPPER_N119, abs=_ACCURACY
        )

    def test_lower_all_successes(self):
        assert lower(20, 20) == pytest.approx(_ALL_SUCCESS_LOWER_N, abs=_ACCURACY)
        assert lower(1, 1) == pytest.approx(_ALPHA, abs=_ACCURACY)

    def test_upper_one_of_ten(self):
        assert upper(1, 10) == pytest.approx(
            _UPPER_1_OF_10, abs=_REFERENCE_TOLERANCE
        )

    def test_upper_two_of_twenty(self):
        assert upper(2, 20) == pytest.approx(
            _UPPER_2_OF_20, abs=_REFERENCE_TOLERANCE
        )


class TestProperties:
    def test_upper_grows_with_successes(self):
        previous = -1.0
        for successes in range(0, 21):
            value = upper(successes, 20)
            assert value >= previous
            previous = value

    def test_upper_is_complement_of_lower(self):
        for successes in range(0, 21):
            assert upper(successes, 20) == pytest.approx(
                1.0 - lower(20 - successes, 20), abs=_ACCURACY
            )

    def test_limits_bracket_point_estimate(self):
        for successes in range(0, 21):
            share = successes / 20
            assert lower(successes, 20) <= share <= upper(successes, 20)

    def test_extremes(self):
        assert upper(20, 20) == 1.0
        assert lower(0, 20) == 0.0
        assert 0.0 < upper(0, 20) < 1.0
        assert 0.0 < lower(20, 20) < 1.0

    def test_large_trials_is_fast_and_finite(self):
        result = upper(2500, 5000)
        assert math.isfinite(result)
        assert 0.0 < result < 1.0

    def test_higher_confidence_gives_larger_upper_limit(self):
        # Higher confidence demands a wider interval, so the upper limit
        # must grow (and the lower limit must shrink) with confidence.
        assert upper(3, 20, confidence=_HIGH_CONFIDENCE) > upper(
            3, 20, confidence=_LOW_CONFIDENCE
        )

    def test_higher_confidence_gives_smaller_lower_limit(self):
        assert lower(3, 20, confidence=_HIGH_CONFIDENCE) < lower(
            3, 20, confidence=_LOW_CONFIDENCE
        )


class TestInvalidInputs:
    @pytest.mark.parametrize("function", [upper, lower])
    @pytest.mark.parametrize(
        "successes, trials, confidence",
        [
            (0, 0, 0.95),      # trials below 1
            (-1, 10, 0.95),    # negative successes
            (11, 10, 0.95),    # successes above trials
            (5, 10, 0.0),      # confidence not in (0, 1)
            (5, 10, 1.0),
            (5, 10, -0.5),
            (5, 10, 1.5),
        ],
    )
    def test_raises_value_error(self, function, successes, trials, confidence):
        with pytest.raises(ValueError):
            function(successes, trials, confidence)
