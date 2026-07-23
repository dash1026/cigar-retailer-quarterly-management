from unittest.mock import Mock

from app.services import import_service
from app.services.import_service import PreparedImport


def test_create_and_activate_reuses_prepared_import(monkeypatch):
    db = Mock()
    batch = Mock()
    confirmed = Mock()
    published = Mock()
    prepared = PreparedImport(customer_rows=[], scoring_rows=[], calculated=[])
    calls: list[tuple[str, object]] = []

    def fake_create(*args, **kwargs):
        calls.append(("create", None))
        return batch, prepared

    def fake_confirm(db_arg, batch_arg, user_id, *, prepared=None):
        assert db_arg is db
        assert batch_arg is batch
        calls.append(("confirm", prepared))
        return confirmed

    def fake_publish(db_arg, batch_arg, user_id):
        assert db_arg is db
        assert batch_arg is confirmed
        calls.append(("publish", None))
        return published

    monkeypatch.setattr(import_service, "_create_batch", fake_create)
    monkeypatch.setattr(import_service, "confirm_batch", fake_confirm)
    monkeypatch.setattr(import_service, "publish_batch", fake_publish)

    result = import_service.create_and_activate_batch(db, 2026, 3, Mock(), Mock(), None, "user-id")

    assert result is published
    assert calls == [("create", None), ("confirm", prepared), ("publish", None)]
