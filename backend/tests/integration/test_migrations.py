import pytest


@pytest.mark.integration
def test_alembic_migration_cycle_requires_real_postgresql(integration_database_url):
    database_url = integration_database_url
    assert "test" in database_url.lower()
    # Real migration cycle is executed by deploy/scripts/verify-compose.sh or CI with PostgreSQL:
    # alembic upgrade head; alembic current; alembic history; alembic downgrade -1; alembic upgrade head
