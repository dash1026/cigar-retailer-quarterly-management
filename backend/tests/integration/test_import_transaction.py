import pytest


@pytest.mark.integration
def test_import_transaction_placeholder(integration_database_url):
    assert integration_database_url
