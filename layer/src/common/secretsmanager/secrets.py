"""Reading and writing secrets in AWS Secrets Manager.

Secret values are never logged or included in error messages by these helpers.
"""

import json
from typing import Any, Union

from common.core.clients import get_secretsmanager_client


def get_secret_string(secret_id: str, version_stage: Union[str, None] = None) -> str:
    """Returns the secret's string value.

    secret_id is the secret name or ARN. version_stage, for example "AWSPREVIOUS",
    selects a version other than the current one.
    """
    kwargs: dict[str, Any] = {"SecretId": secret_id}
    if version_stage:
        kwargs["VersionStage"] = version_stage
    response = get_secretsmanager_client().get_secret_value(**kwargs)
    if "SecretString" not in response:
        raise ValueError(f"Secret {secret_id} is binary; use get_secret_binary instead")
    return response["SecretString"]


def get_secret_binary(secret_id: str, version_stage: Union[str, None] = None) -> bytes:
    """Returns the secret's binary value."""
    kwargs: dict[str, Any] = {"SecretId": secret_id}
    if version_stage:
        kwargs["VersionStage"] = version_stage
    response = get_secretsmanager_client().get_secret_value(**kwargs)
    if "SecretBinary" not in response:
        raise ValueError(
            f"Secret {secret_id} is a string; use get_secret_string instead"
        )
    return response["SecretBinary"]


def get_secret_json(
    secret_id: str, version_stage: Union[str, None] = None
) -> dict[str, Any]:
    """Returns a secret stored as a JSON object, for example database credentials."""
    value = json.loads(get_secret_string(secret_id, version_stage=version_stage))
    if not isinstance(value, dict):
        raise ValueError(f"Secret {secret_id} does not contain a JSON object")
    return value


def create_secret(
    name: str,
    value: Union[str, dict[str, Any]],
    description: Union[str, None] = None,
) -> str:
    """Creates a secret and returns its ARN. A dict value is stored as JSON."""
    kwargs: dict[str, Any] = {"Name": name, "SecretString": _serialize(value)}
    if description:
        kwargs["Description"] = description
    return get_secretsmanager_client().create_secret(**kwargs)["ARN"]


def put_secret_value(secret_id: str, value: Union[str, dict[str, Any]]) -> str:
    """Stores a new version of the secret and returns its VersionId.

    A dict value is stored as JSON.
    """
    response = get_secretsmanager_client().put_secret_value(
        SecretId=secret_id,
        SecretString=_serialize(value),
    )
    return response["VersionId"]


def delete_secret(secret_id: str, recovery_window_days: int = 7) -> None:
    """Schedules the secret for deletion after the recovery window (7-30 days).

    The secret can be restored until the window ends. Use the Secrets Manager API
    directly if you need immediate, permanent deletion.
    """
    if not 7 <= recovery_window_days <= 30:
        raise ValueError("recovery_window_days must be between 7 and 30")
    get_secretsmanager_client().delete_secret(
        SecretId=secret_id,
        RecoveryWindowInDays=recovery_window_days,
    )


def _serialize(value: Union[str, dict[str, Any]]) -> str:
    if isinstance(value, dict):
        return json.dumps(value)
    return value
