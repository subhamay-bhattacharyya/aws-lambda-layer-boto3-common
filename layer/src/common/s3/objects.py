"""Single-object and listing operations on S3 buckets."""

from typing import Any, Union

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


def list_objects(
    bucket: str,
    prefix: str = "",
    max_keys: Union[int, None] = None,
) -> list[dict[str, Any]]:
    """Returns the objects under the prefix, following every page.

    Each item has "Key", "Size", "LastModified", "ETag" and "StorageClass", as S3
    returns them. An empty list means no objects match. Pass max_keys to stop after
    that many objects; the default lists everything, so use a prefix on large buckets.
    """
    paginator = get_s3_client().get_paginator("list_objects_v2")
    config = {"MaxItems": max_keys} if max_keys else {}
    objects: list[dict[str, Any]] = []
    for page in paginator.paginate(
        Bucket=bucket, Prefix=prefix, PaginationConfig=config
    ):
        objects.extend(page.get("Contents", []))
    return objects
