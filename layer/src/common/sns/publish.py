"""Publishing messages to SNS topics."""

from typing import Any, Union

from common.core.clients import get_sns_client


def publish(
    topic_arn: str,
    message: str,
    subject: Union[str, None] = None,
    attributes: Union[dict[str, Any], None] = None,
) -> str:
    """Publishes the message and returns its MessageId.

    Attributes use the SNS MessageAttributes format, for example
    {"event": {"DataType": "String", "StringValue": "created"}}.
    """
    kwargs: dict[str, Any] = {"TopicArn": topic_arn, "Message": message}
    if subject:
        kwargs["Subject"] = subject
    if attributes:
        kwargs["MessageAttributes"] = attributes
    return get_sns_client().publish(**kwargs)["MessageId"]
