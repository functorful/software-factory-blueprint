"""Exact (Clopper-Pearson) one-sided confidence limits for a binomial share.

The limits are found by bisection on the binomial distribution function,
which is evaluated with logarithms (``math.lgamma``) so that large numbers
of trials neither overflow nor take more than a fraction of a second.
"""

from __future__ import annotations

import math

__all__ = ["lower", "upper"]

# Bisection is run until the bracket is narrower than this, which is well
# below the required accuracy of 1e-9.
_BRACKET_TOLERANCE = 1e-12
# Hard cap on bisection iterations; 2**-200 is far below _BRACKET_TOLERANCE,
# so this only guards against pathological floating-point stalls.
_MAX_ITERATIONS = 200

_DEFAULT_CONFIDENCE = 0.95


def _log_binomial_coefficient(trials: int, successes: int) -> float:
    """log of C(trials, successes) via lgamma."""
    return (
        math.lgamma(trials + 1)
        - math.lgamma(successes + 1)
        - math.lgamma(trials - successes + 1)
    )


def _binomial_cdf(successes: int, trials: int, probability: float) -> float:
    """P(X <= successes) for X ~ Binomial(trials, probability).

    Evaluated as a sum of logarithmically computed point probabilities so
    that it neither overflows nor underflows for large ``trials``.
    """
    if probability <= 0.0:
        return 1.0 if successes >= 0 else 0.0
    if probability >= 1.0:
        return 1.0 if successes >= trials else 0.0
    if successes >= trials:
        return 1.0
    if successes < 0:
        return 0.0

    log_p = math.log(probability)
    log_1_minus_p = math.log1p(-probability)
    total = 0.0
    for x in range(successes + 1):
        total += math.exp(
            _log_binomial_coefficient(trials, x)
            + x * log_p
            + (trials - x) * log_1_minus_p
        )
    return min(total, 1.0)


def _validate(successes: int, trials: int, confidence: float) -> None:
    if trials < 1:
        raise ValueError("trials must be at least 1")
    if not 0 <= successes <= trials:
        raise ValueError("successes must satisfy 0 <= successes <= trials")
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence must satisfy 0 < confidence < 1")


def _bisect(
    target: float,
    successes: int,
    trials: int,
    decreasing: bool,
) -> float:
    """Solve _binomial_cdf(successes, trials, p) == target for p in (0, 1).

    The binomial CDF is decreasing in p.  ``decreasing`` selects which side
    of the root is reported so that the returned value is the correct one-
    sided limit for the caller's inequality.
    """
    low, high = 0.0, 1.0
    for _ in range(_MAX_ITERATIONS):
        if high - low < _BRACKET_TOLERANCE:
            break
        mid = (low + high) / 2.0
        if _binomial_cdf(successes, trials, mid) > target:
            low = mid
        else:
            high = mid
    return low if decreasing else high


def upper(
    successes: int, trials: int, confidence: float = _DEFAULT_CONFIDENCE
) -> float:
    """One-sided upper confidence limit for a binomial share.

    The largest ``p`` such that P(X <= successes | trials, p) is at least
    ``1 - confidence``.  Returns 1.0 when ``successes == trials``.
    """
    _validate(successes, trials, confidence)
    if successes >= trials:
        return 1.0
    # CDF is decreasing in p; the upper limit is the largest p whose CDF is
    # still >= 1 - confidence, i.e. the left edge of the root bracket.
    return _bisect(1.0 - confidence, successes, trials, decreasing=True)


def lower(
    successes: int, trials: int, confidence: float = _DEFAULT_CONFIDENCE
) -> float:
    """One-sided lower confidence limit for a binomial share.

    The smallest ``p`` such that P(X >= successes | trials, p) is at least
    ``1 - confidence``.  Returns 0.0 when ``successes == 0``.
    """
    _validate(successes, trials, confidence)
    if successes <= 0:
        return 0.0
    # P(X >= successes) >= 1 - confidence  <=>  P(X <= successes - 1) <=
    # confidence; the lower limit is the right edge of the root bracket of
    # the CDF at successes - 1 against confidence.
    return _bisect(confidence, successes - 1, trials, decreasing=False)
