"""Subscribing and unsubscribing endpoints to SNS topics."""

from typing import Any, Union

from common.core.clients import get_sns_client


def subscribe(
    topic_arn: str,
    protocol: str,
    endpoint: str,
    attributes: Union[dict[str, str], None] = None,
) -> str:
    """Subscribes the endpoint to the topic and returns the SubscriptionArn.

    Protocol is one of "sqs", "lambda", "email", "sms", "http" or "https", for example
    subscribe(topic, "sqs", queue_arn). Endpoints that need confirmation, such as email
    and http(s), return "pending confirmation" until the owner confirms.
    """
    kwargs: dict[str, Any] = {"TopicArn": topic_arn, "Protocol": protocol, "Endpoint": endpoint}
    if attributes:
        kwargs["Attributes"] = attributes
    return get_sns_client().subscribe(**kwargs)["SubscriptionArn"]


def unsubscribe(subscription_arn: str) -> None:
    """Removes the subscription. Unsubscribing an already removed subscription is not an error."""
    get_sns_client().unsubscribe(SubscriptionArn=subscription_arn)
