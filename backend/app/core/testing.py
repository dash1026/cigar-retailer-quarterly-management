from pathlib import Path

from app.core.config import get_settings


def test_database_url() -> str:
    settings = get_settings()
    if not settings.test_database_url:
        raise RuntimeError("TEST_DATABASE_URL is required for integration tests")
    if "test" not in settings.test_database_url.lower():
        raise RuntimeError("TEST_DATABASE_URL must point to an isolated test database")
    return settings.test_database_url


def ensure_test_dir(path: Path) -> Path:
    if "test" not in str(path).lower() and ".pytest" not in str(path).lower():
        raise RuntimeError(f"refusing to use non-test path: {path}")
    path.mkdir(parents=True, exist_ok=True)
    return path
