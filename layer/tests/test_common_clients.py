from unittest.mock import MagicMock

import pytest

import common.core.clients as clients
from common.core.retry import BOTO_CONFIG


@pytest.fixture(autouse=True)
def _clear_client_caches():
    for name in ("get_s3_client", "get_dynamodb_resource", "get_sns_client", "get_sqs_client"):
        getattr(clients, name).cache_clear()
    yield
    for name in ("get_s3_client", "get_dynamodb_resource", "get_sns_client", "get_sqs_client"):
        getattr(clients, name).cache_clear()


def test_retry_config_uses_standard_mode_with_five_attempts():
    assert BOTO_CONFIG.retries == {"mode": "standard", "max_attempts": 5}


@pytest.mark.parametrize(
    "getter, service, kind",
    [
        ("get_s3_client", "s3", "client"),
        ("get_sns_client", "sns", "client"),
        ("get_sqs_client", "sqs", "client"),
        ("get_dynamodb_resource", "dynamodb", "resource"),
    ],
)
def test_getters_create_service_once_with_shared_config(monkeypatch, getter, service, kind):
    factory = MagicMock(name=kind)
    monkeypatch.setattr(clients.boto3, kind, factory)

    first = getattr(clients, getter)()
    second = getattr(clients, getter)()

    factory.assert_called_once_with(service, config=BOTO_CONFIG)
    assert first is second
