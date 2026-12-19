import hashlib
import os
import sys
import zipfile
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

import build_desktop  # noqa: E402


def test_release_archive_ignores_file_mtimes_and_writes_checksum(tmp_path, monkeypatch):
    source_dir = tmp_path / "release"
    (source_dir / "nested").mkdir(parents=True)
    (source_dir / "nested" / "asset.txt").write_text("stable contents", encoding="utf-8")
    (source_dir / "manifest.json").write_text('{"version":"3.4.0"}\n', encoding="utf-8")
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")

    archive_path = tmp_path / "release.zip"
    build_desktop.create_reproducible_archive(str(source_dir), str(archive_path))
    first_digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()

    os.utime(source_dir / "nested" / "asset.txt", (1800000000, 1800000000))
    os.utime(source_dir / "manifest.json", (1600000000, 1600000000))
    build_desktop.create_reproducible_archive(str(source_dir), str(archive_path))
    second_digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()

    assert second_digest == first_digest
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.namelist() == ["manifest.json", "nested/asset.txt"]
        assert all(entry.date_time == (2023, 11, 14, 22, 13, 20) for entry in archive.infolist())

    sidecar_path = build_desktop.write_sha256_sidecar(str(archive_path))
    assert Path(sidecar_path).read_text(encoding="ascii") == f"{second_digest}  release.zip\n"


@pytest.mark.parametrize("value", ["not-a-timestamp", "-1", "4354819200"])
def test_source_date_epoch_rejects_invalid_values(monkeypatch, value):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", value)

    with pytest.raises(ValueError, match="SOURCE_DATE_EPOCH"):
        build_desktop.source_date_epoch()
