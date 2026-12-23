"""Verify the approved PyPI snapshot locally without extracting records."""

from hashlib import file_digest
from pathlib import Path
from zipfile import ZipFile

ARCHIVE = Path(__file__).resolve().parents[1] / ".threatlens/osv/osv-scalibr/PyPI/all.zip"
SHA256 = "cf92c0581896896baa26a84ebbe5eee87cbd32c45824aa1e2acb097356352e77"


def verify(path: Path = ARCHIVE) -> int:
    if not path.is_file():
        raise FileNotFoundError("Offline PyPI archive unavailable")
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != SHA256:
            raise ValueError("Unapproved PyPI archive digest")
        stream.seek(0)
        with ZipFile(stream) as archive:
            if not archive.infolist() or archive.testzip() is not None:
                raise ValueError("Invalid PyPI archive")
            return len(archive.infolist())


if __name__ == "__main__":
    print("Verified PyPI archive entries:", verify())
