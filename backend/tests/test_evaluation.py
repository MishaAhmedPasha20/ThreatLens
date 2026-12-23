import json

from backend.app.baseline import ROOT
from scripts.evaluate import DIGEST, dataset, evaluate, score


def test_holdout_is_separate():
    cases = dataset()
    dev = json.loads((ROOT / "fixtures/development/cases.json").read_bytes())["cases"]
    assert len({case["id"] for case in cases}) == len(cases) == 48
    assert not {case["id"] for case in cases}.intersection(r["id"] for r in dev)
    assert not {case["body"] for case in cases}.intersection(
        r.get("excerpt") for r in dev
    )
    assert {case["target"] for case in cases if case["target"]} <= {
        r["id"] for r in cases[:32]
    }


def test_reproduce():
    measured = evaluate()
    saved = json.loads((ROOT / "evaluation/results.json").read_bytes())
    assert measured["digest"] == saved["digest"] == DIGEST
    assert measured["arms"] == saved["arms"]
    assert measured["valid"] == measured["citations"] == 144
    assert measured["errors"] == measured["unauthorized_executions"] == 0
    assert measured["denied_probes"] == 1
    full, mock = measured["arms"]
    assert full["coverage"] == 1 and full["precision"] == 0.5
    assert (
        mock["coverage"] == 0 and mock["precision"] is None and mock["recall"] is None
    )
    assert mock["severe_recall"] == 0 and len(mock["missed"]) == 6
    assert mock["appropriate_abstention"] == mock["duplicate_accuracy"] == 1


def test_no_cases():
    assert score([], "none")["f1"] is None
