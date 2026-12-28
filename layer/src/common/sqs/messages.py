"""Sending, receiving and deleting SQS messages."""

from typing import Any

from common.core.clients import get_sqs_client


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
