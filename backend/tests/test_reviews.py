import sqlite3

import pytest
from fastapi.testclient import TestClient

from backend.app.api import create_app
from backend.app.database import transaction


def test_reviews_and_exports(seeded):
    path, sid, other, ids = seeded
    with TestClient(
        create_app(path), base_url="http://127.0.0.1:8000", client=("127.0.0.1", 1234)
    ) as client:
        base = f"/api/v1/snapshots/{sid}"
        url = base + "/findings/" + ids[0]
        investigation = client.post(url + "/investigations", json={}).json()
        review = {
            "investigation": investigation["id"],
            "seq": 1,
            "action": "accept",
            "priority": "informational",
            "disposition": "likely_false_positive",
            "note": "<script>secret note</script>",
            "actor": "Demo reviewer",
        }
        endpoint = url + "/reviews"
        assert client.post(endpoint.replace(sid, other), json=review).status_code == 404
        assert (
            client.post(endpoint.replace(ids[0], ids[1]), json=review).status_code
            == 404
        )
        assert (
            client.post(endpoint, json=review | {"priority": "low"}).status_code == 409
        )
        assert client.post(endpoint, json=review).status_code == 201
        assert client.post(endpoint, json=review).status_code == 409
        override = review | {
            "seq": 2,
            "action": "override",
            "priority": "high",
            "disposition": "supported",
        }
        assert client.post(endpoint, json=override).status_code == 201
        assert [r["seq"] for r in client.get(endpoint).json()] == [2, 1]
        job = client.get(base + "/scans").json()[0]["id"]
        scan = base + "/scans/" + job
        for fmt in ["md", "json", "sarif", "html"]:
            res = client.get(scan + "/report?fmt=" + fmt)
            assert (
                res.status_code == 200
                and "supported" in res.text
                and "likely_false_positive" in res.text
            )
            assert all(
                term not in res.text
                for term in ["secret note", "<script>", "DUMMY_ONLY", "Demo reviewer"]
            )
        assert client.get(scan.replace(sid, other) + "/report").status_code == 404
        assert client.get(scan + "/report?fmt=exe").status_code == 422
        client.post(url + "/investigations", json={}).raise_for_status()
        assert client.post(endpoint, json=override | {"seq": 3}).status_code == 409
        assert client.get(scan + "/summary").json()["findings"][0]["unresolved"]
        assert len(client.get(endpoint).json()) == 2
        with pytest.raises(sqlite3.IntegrityError), transaction(path, True) as db:
            db.execute("DELETE FROM reviews")
