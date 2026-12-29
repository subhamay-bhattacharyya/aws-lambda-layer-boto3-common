"""Single-item, query and scan operations on DynamoDB tables."""

from typing import Any

from common.core.clients import get_dynamodb_resource


def _table(table_name: str):
    return get_dynamodb_resource().Table(table_name)


def get_item(table_name: str, key: dict[str, Any]) -> dict[str, Any] | None:
    """Returns the item for the key, or None if it does not exist."""
    return _table(table_name).get_item(Key=key).get("Item")


def put_item(table_name: str, item: dict[str, Any]) -> None:
    """Writes the item, replacing any existing item with the same key."""
    _table(table_name).put_item(Item=item)


def delete_item(table_name: str, key: dict[str, Any]) -> None:
    """Deletes the item with the key. Deleting a missing item is not an error."""
    _table(table_name).delete_item(Key=key)


def update_item(
    table_name: str,
    key: dict[str, Any],
    updates: dict[str, Any],
) -> dict[str, Any]:
    """Sets the given attributes on an existing item and returns the new attributes.

    Attribute names are passed through placeholders, so reserved words such as
    "status" or "name" are safe to use.
    """
    names = {f"#{name}": name for name in updates}
    values = {f":{name}": value for name, value in updates.items()}
    expression = "SET " + ", ".join(f"#{name} = :{name}" for name in updates)

    response = _table(table_name).update_item(
        Key=key,
        UpdateExpression=expression,
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
        ReturnValues="ALL_NEW",
    )
    return response.get("Attributes", {})


def query(table_name: str, key_condition: Any, **kwargs) -> list[dict[str, Any]]:
    """Returns the first page of results.

    Pass ExclusiveStartKey from the response's LastEvaluatedKey to fetch more pages.
    """
    response = _table(table_name).query(KeyConditionExpression=key_condition, **kwargs)
    return response.get("Items", [])


def scan(table_name: str, **kwargs) -> list[dict[str, Any]]:
    """Returns the first page of a table scan. Scans read every item, so prefer query when possible.

    Pass ExclusiveStartKey from the response's LastEvaluatedKey to fetch more pages.
    """
    response = _table(table_name).scan(**kwargs)
    return response.get("Items", [])
