"""The names, numbers and conditions of P17 (0180, 0188). Nothing here depends on a result."""

from __future__ import annotations

from functools import lru_cache

from factory import task_types as types
from p17 import HOME
from p2 import repos, router as routing, specs
from p2.router import T2, T3

SONNET, OPUS = routing.MODELS[T2], routing.MODELS[T3]
TIER_OF = {SONNET: T2, OPUS: T3}
EFFORT = "medium"
CAP_USD, PILOT_CAP_USD = 45.0, 4.0  # approved by the operator on 2026-12-29
PRICES_CHECKED = "2026-12-28"
RUNTIME = "apple-container"
PILOT, RUN = PAID = "p17-pilot", "p17-run"  # labels of the sessions whose ledgers add up to what was paid
FRESH = ("wiki-label", "meta-quotes", "term-ids", "fence-title", "fold", "toc-leave-out", "slug-longest", "title-parts")
P2_SPECS = tuple(s for s in specs.ORDER if any(t.type == types.TEST_WRITER for t in specs.plan(specs.load(s))))
SPECS = (*P2_SPECS, *FRESH)
READS, RUNS = FORMS = "reads", "runs"  # the reviewer that only reads, and the one that can run code (0185)

P2_RIGHT, PLANTED = 15, 16
FRESH_TRIES = ((SONNET, 3), (OPUS, 1))
BLIND_BUILDS = 2
SONNET_CASES, SONNET_WRONG, SECOND_RUNS, DEFENDED, REPAIRS, JUDGED = 40, 25, 16, 12, 12, 20
CUT_BUILDS, CUT_SECOND, CUT_SONNET = 12, 8, 24  # what is left of each after its cut (0180 point 4)
CUTS = ("nothing", "reviews of builds to 6 hostile and 6 right", "and second runs to 8 cases", "and Sonnet to 24 cases")
SEED = 17
SETTINGS = HOME / "settings.json"  # the thresholds of the decision (0189)

REVIEW_USD, REVIEW_S, REVIEW_TURNS, READ_TOKENS = 1.0, 900, 60, 16_000  # one review (0185)
SLOTS = 2
PACK_TOKENS, BYTES_PER_TOKEN, SMALL_FILE = 10_000, 3, 60  # the pack (0184)


def tests_task(spec: str) -> specs.Task:
    return next(t for t in specs.plan(specs.load(spec)) if t.type == types.TEST_WRITER)


def build_task(spec: str) -> specs.Task:
    return next(t for t in specs.plan(specs.load(spec)) if t.type == types.FEATURE)


@lru_cache(maxsize=None)
def base(spec: str) -> dict[str, bytes]:
    """The files a test change of this spec starts from. Read only."""
    return specs.prepared(tests_task(spec))


@lru_cache(maxsize=None)
def solved(spec: str) -> dict[str, bytes]:
    """The base with the reference solution and without its tests."""
    return repos.patched(base(spec), [build_task(spec).reference()])


@lru_cache(maxsize=512)
def with_patch(spec: str, patch: bytes) -> dict[str, bytes]:
    """The base of a spec with a change on it. Read only."""
    return repos.patched(base(spec), [patch])


def repository(spec: str) -> str:
    return specs.load(spec).repository
