from hashlib import sha256
from zipfile import ZipFile

import pytest

from scripts import check_advisories as cache


def test_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        cache.verify(tmp_path / "missing.zip")


def test_changed(tmp_path, monkeypatch):
    path = tmp_path / "sample.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr("marker", "synthetic")
    monkeypatch.setattr(cache, "SHA256", sha256(path.read_bytes()).hexdigest())
    assert cache.verify(path) == 1
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="digest"):
        cache.verify(path)
