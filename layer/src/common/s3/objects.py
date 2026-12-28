"""Single-object operations on S3 buckets."""

from typing import Union

from common.core.clients import get_s3_client


def put_object(
    bucket: str,
    key: str,
    body: Union[bytes, str],
    content_type: Union[str, None] = None,
) -> None:
    """Uploads the body to the key, replacing any existing object."""
    extra = {"ContentType": content_type} if content_type else {}
    get_s3_client().put_object(Bucket=bucket, Key=key, Body=body, **extra)


def get_object(bucket: str, key: str) -> bytes:
    """Returns the object's content as bytes."""
    response = get_s3_client().get_object(Bucket=bucket, Key=key)
    return response["Body"].read()


def delete_object(bucket: str, key: str) -> None:
    """Deletes the object at the key. Deleting a missing key is not an error."""
    get_s3_client().delete_object(Bucket=bucket, Key=key)
