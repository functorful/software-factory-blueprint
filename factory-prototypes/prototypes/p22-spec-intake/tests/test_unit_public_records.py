"""What a signed record may say about the held-out ideas and the private pages (record 0217)."""

from __future__ import annotations

import json

import pytest

from p22 import report

HELD_OUT, SHOWN = "a-private-idea", "a-public-idea"
SECRET, OPEN = "words of a private idea", "words of a public idea"
pytestmark = pytest.mark.unit


def _found() -> dict:
    def rows(idea: str, words: str) -> tuple[dict, dict]:
        return ({"idea": idea, "recovered": 0.5, "scores": [{"probe": "P1", "fact": "F1", "verdict": "wrong", "answer": words}]},
                {"idea": idea, "recovered": 0.5, "questions": [words, words], "changed": [words]})

    both = [rows(HELD_OUT, SECRET), rows(SHOWN, OPEN)]
    return {"m1": {"rows": [b[0] for b in both]}, "m2": {"rows": [b[1] for b in both]}, "m5": {"pages": [{"page": "a", "approved": False, "why": SECRET}]}}


def test_the_words_of_private_material_are_left_out():
    text = json.dumps(report.public(_found(), {HELD_OUT}))
    assert SECRET not in text
    assert text.count(OPEN) == 4


def test_every_row_and_number_stays():
    kept = report.public(_found(), {HELD_OUT})
    assert kept["m1"]["rows"][0]["scores"] == [{"probe": "P1", "fact": "F1", "verdict": "wrong"}]
    assert (kept["m2"]["rows"][0]["questions"], kept["m2"]["rows"][0]["changed"]) == (2, 1)
    assert kept["m5"]["pages"] == [{"page": "a", "approved": False}]


def test_a_missing_part_stays_missing():
    found = _found() | {"m5": {"value": report.NOT_MEASURED}}
    assert report.public(found, {HELD_OUT})["m5"] == {"value": report.NOT_MEASURED}
