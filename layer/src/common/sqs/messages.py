"""Sending, receiving and deleting SQS messages."""

from typing import Any

from common.core.clients import get_sqs_client

MAX_BATCH_ENTRIES = 10  # SQS limit per batch call


def send_message(queue_url: str, body: str, delay_seconds: int = 0) -> str:
    """Sends the message and returns its MessageId."""
    response = get_sqs_client().send_message(
        QueueUrl=queue_url,
        MessageBody=body,
        DelaySeconds=delay_seconds,
    )
    return response["MessageId"]


def receive_messages(
    queue_url: str,
    max_messages: int = 1,
    wait_time_seconds: int = 0,
) -> list[dict[str, Any]]:
    """Returns up to max_messages (1-10) received messages.

    Each message must be deleted with delete_message after it is processed,
    or it becomes visible again when the queue's visibility timeout expires.
    """
    response = get_sqs_client().receive_message(
        QueueUrl=queue_url,
        MaxNumberOfMessages=max_messages,
        WaitTimeSeconds=wait_time_seconds,
    )
    return response.get("Messages", [])


def delete_message(queue_url: str, receipt_handle: str) -> None:
    """Deletes a received message using its receipt handle."""
    get_sqs_client().delete_message(QueueUrl=queue_url, ReceiptHandle=receipt_handle)


def _check_batch_size(entries: list) -> None:
    if not 1 <= len(entries) <= MAX_BATCH_ENTRIES:
        raise ValueError(f"SQS batches take 1-{MAX_BATCH_ENTRIES} entries, got {len(entries)}")


def send_message_batch(queue_url: str, entries: list[dict[str, Any]]) -> dict[str, Any]:
    """Sends up to 10 messages in one call.

    Each entry needs "Id" and "MessageBody". Returns the response with "Successful"
    and "Failed" lists; check "Failed" because SQS reports per-entry errors there.
    """
    _check_batch_size(entries)
    return get_sqs_client().send_message_batch(QueueUrl=queue_url, Entries=entries)


def delete_message_batch(queue_url: str, entries: list[dict[str, Any]]) -> dict[str, Any]:
    """Deletes up to 10 received messages in one call.

    Each entry needs "Id" and "ReceiptHandle". Returns the response with "Successful"
    and "Failed" lists.
    """
    _check_batch_size(entries)
    return get_sqs_client().delete_message_batch(QueueUrl=queue_url, Entries=entries)
