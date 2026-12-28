"""Batch writes and deletes with retry of unprocessed items."""

import random
import time
from collections.abc import Iterable, Iterator, Sequence
from typing import Any

from boto3.dynamodb.types import TypeSerializer

from common.core.clients import get_dynamodb_resource

MAX_BATCH_SIZE = 25  # DynamoDB limit per BatchWriteItem call
MAX_ATTEMPTS = 8
BASE_DELAY_SECONDS = 0.05
MAX_DELAY_SECONDS = 2.0

_serializer = TypeSerializer()


def _client():
    return get_dynamodb_resource().meta.client


def _chunks(requests: Sequence[dict], size: int) -> Iterator[list[dict]]:
    for start in range(0, len(requests), size):
        yield list(requests[start : start + size])


def _serialize(values: dict[str, Any]) -> dict[str, Any]:
    return {name: _serializer.serialize(value) for name, value in values.items()}


def _write_with_retry(table_name: str, requests: list[dict]) -> None:
    """Sends one batch, resubmitting unprocessed items with exponential backoff and jitter."""
    pending = requests
    for attempt in range(MAX_ATTEMPTS):
        response = _client().batch_write_item(RequestItems={table_name: pending})
        pending = response.get("UnprocessedItems", {}).get(table_name, [])
        if not pending:
            return
        delay = min(MAX_DELAY_SECONDS, BASE_DELAY_SECONDS * (2**attempt))
        time.sleep(random.uniform(0, delay))

    raise RuntimeError(
        f"{len(pending)} item(s) in table {table_name} still unprocessed "
        f"after {MAX_ATTEMPTS} attempts"
    )


def _run(table_name: str, requests: Iterable[dict]) -> None:
    for chunk in _chunks(list(requests), MAX_BATCH_SIZE):
        _write_with_retry(table_name, chunk)


def batch_put(table_name: str, items: Iterable[dict[str, Any]]) -> None:
    """Writes items in batches of 25, retrying unprocessed items.

    Items are replaced if their keys already exist. Values must be DynamoDB-compatible,
    so use Decimal rather than float for numbers.
    """
    _run(
        table_name,
        ({"PutRequest": {"Item": _serialize(item)}} for item in items),
    )


def batch_delete(table_name: str, keys: Iterable[dict[str, Any]]) -> None:
    """Deletes items by primary key in batches of 25, retrying unprocessed items."""
    _run(
        table_name,
        ({"DeleteRequest": {"Key": _serialize(key)}} for key in keys),
    )
