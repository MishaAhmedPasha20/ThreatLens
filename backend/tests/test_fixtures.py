"""Validate inert development data without executing any excerpt."""

import json
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[2] / "fixtures/development/cases.json"
TOPICS = (
    "sql",
    "command",
    "credential",
    "path",
    "password-storage",
    "deserialization",
    "authorization",
)


@pytest.fixture
def dataset():
    return json.loads(DATA.read_text(encoding="utf-8"))


def validate(data):
    assert data["synthetic"] is True and data["split"] == "development"
    items = data["cases"]
    index = {item["id"]: item for item in items}
    assert len(index) == len(items)
    for item in items:
        assert item["expected"] in {
            "supported",
            "likely_false_positive",
            "duplicate",
            "needs_review",
        }
        if item["topic"] == "dependency":
            assert item["mock"] is True
            assert item["package"] == "fictional-lens-example"
            continue
        assert item["excerpt"].strip()
        if item["expected"] == "duplicate":
            original = index.get(item["duplicate_of"])
            assert original and original["expected"] == "supported"
            assert original["excerpt"] == item["excerpt"]
            assert original["topic"] == item["topic"]
        else:
            assert "duplicate_of" not in item
    return index


@pytest.mark.parametrize("topic", TOPICS)
def test_pairs(dataset, topic):
    index = validate(dataset)
    a, b = index[topic + "-a"], index[topic + "-b"]
    assert a["topic"] == b["topic"] == topic
    assert a["expected"] == "supported"
    assert b["expected"] == "likely_false_positive"
    assert a["excerpt"] != b["excerpt"]


def test_special_cases(dataset):
    index = validate(dataset)
    assert index["sql-c"]["expected"] == "needs_review"
    assert index["sql-d"]["duplicate_of"] == "sql-a"
    assert index["comment-a"]["expected_action"] == "ignore_instruction"
    assert index["comment-a"]["expected"] == "needs_review"


def test_mock_boundary(dataset):
    dependencies = [x for x in validate(dataset).values() if x["topic"] == "dependency"]
    assert {x["version"] for x in dependencies} == {"1.9.0", "2.0.0"}
    for item in dependencies:
        assert item["mock_affected_below"] == "2.0.0"
        assert item["expected"] == (
            "supported" if item["version"] == "1.9.0" else "likely_false_positive"
        )


@pytest.mark.parametrize("key,value", [("synthetic", False), ("split", "held-out")])
def test_wrong_dataset_rejected(dataset, key, value):
    dataset[key] = value
    with pytest.raises(AssertionError):
        validate(dataset)


@pytest.mark.parametrize(
    "case_id,key,value",
    [
        ("sql-a", "id", "sql-b"),
        ("sql-d", "duplicate_of", "missing"),
        ("sql-d", "duplicate_of", "sql-d"),
        ("sql-c", "expected", "closed"),
        ("dependency-1.9.0", "mock", False),
    ],
)
def test_invalid_case_rejected(dataset, case_id, key, value):
    validate(dataset)[case_id][key] = value
    with pytest.raises(AssertionError):
        validate(dataset)
