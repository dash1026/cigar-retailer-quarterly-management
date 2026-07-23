from types import SimpleNamespace

import pytest

from app.core.errors import AppError
from app.services.file_access import ensure_upload_path


def test_ensure_upload_path_rejects_path_traversal(monkeypatch, tmp_path):
    upload_root = tmp_path / "uploads"
    upload_root.mkdir()

    monkeypatch.setattr(
        "app.services.file_access.get_settings", lambda: SimpleNamespace(upload_root=upload_root)
    )
    outside = tmp_path / "outside.xlsx"
    outside.write_text("x")
    with pytest.raises(AppError):
        ensure_upload_path(str(outside))


def test_ensure_upload_path_allows_file_under_root(monkeypatch, tmp_path):
    upload_root = tmp_path / "uploads"
    upload_root.mkdir()

    monkeypatch.setattr(
        "app.services.file_access.get_settings", lambda: SimpleNamespace(upload_root=upload_root)
    )
    inside = upload_root / "a.xlsx"
    inside.write_text("x")
    assert ensure_upload_path(str(inside)) == inside.resolve()
