import pytest


@pytest.mark.api
def test_health_requires_running_services(integration_database_url):
    assert integration_database_url
