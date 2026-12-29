"""Reading and writing parameters in SSM Parameter Store."""

from typing import Any, Union

from common.core.clients import get_ssm_client

MAX_GET_PARAMETERS = 10  # SSM limit per GetParameters call


def get_parameter(name: str, decrypt: bool = True) -> str:
    """Returns the parameter's value. Raises if the parameter does not exist.

    decrypt applies to SecureString parameters and is ignored for other types.
    """
    response = get_ssm_client().get_parameter(Name=name, WithDecryption=decrypt)
    return response["Parameter"]["Value"]


def get_parameters(names: list[str], decrypt: bool = True) -> dict[str, str]:
    """Returns a name-to-value dict for the given parameters, in batches of 10.

    Raises ValueError listing any names that do not exist, so a typo is not silently skipped.
    """
    client = get_ssm_client()
    values: dict[str, str] = {}
    invalid: list[str] = []
    for start in range(0, len(names), MAX_GET_PARAMETERS):
        batch = names[start : start + MAX_GET_PARAMETERS]
        response = client.get_parameters(Names=batch, WithDecryption=decrypt)
        values.update({p["Name"]: p["Value"] for p in response.get("Parameters", [])})
        invalid.extend(response.get("InvalidParameters", []))
    if invalid:
        raise ValueError(f"Parameters not found: {', '.join(invalid)}")
    return values


def get_parameters_by_path(
    path: str, recursive: bool = True, decrypt: bool = True
) -> dict[str, str]:
    """Returns every parameter under the path as a name-to-value dict, following all pages."""
    paginator = get_ssm_client().get_paginator("get_parameters_by_path")
    values: dict[str, str] = {}
    for page in paginator.paginate(Path=path, Recursive=recursive, WithDecryption=decrypt):
        values.update({p["Name"]: p["Value"] for p in page.get("Parameters", [])})
    return values


def put_parameter(
    name: str,
    value: str,
    secure: bool = False,
    description: Union[str, None] = None,
    overwrite: bool = False,
) -> int:
    """Writes a parameter and returns its version number.

    secure=True stores a SecureString encrypted with the account's default KMS key.
    overwrite=False makes the call fail if the parameter already exists.
    """
    kwargs: dict[str, Any] = {
        "Name": name,
        "Value": value,
        "Type": "SecureString" if secure else "String",
        "Overwrite": overwrite,
    }
    if description:
        kwargs["Description"] = description
    return get_ssm_client().put_parameter(**kwargs)["Version"]


def delete_parameter(name: str) -> None:
    """Deletes the parameter."""
    get_ssm_client().delete_parameter(Name=name)
