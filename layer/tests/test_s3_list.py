"""Tests for S3 list_objects."""

from unittest.mock import MagicMock

import pytest

import common.s3.objects as s3


@pytest.fixture
def s3_client(monkeypatch):
    client = MagicMock()
    paginator = MagicMock()
    client.get_paginator.return_value = paginator
    monkeypatch.setattr(s3, "get_s3_client", lambda: client)
    return client


def _obj(key):
    return {"Key": key, "Size": 1, "ETag": '"e"', "StorageClass": "STANDARD"}


def test_list_objects_follows_all_pages(s3_client):
    paginator = s3_client.get_paginator.return_value
    paginator.paginate.return_value = [
        {"Contents": [_obj("a/1"), _obj("a/2")]},
        {"Contents": [_obj("a/3")]},
    ]

    result = s3.list_objects("bucket", prefix="a/")

    assert [o["Key"] for o in result] == ["a/1", "a/2", "a/3"]
    s3_client.get_paginator.assert_called_once_with("list_objects_v2")
    paginator.paginate.assert_called_once_with(Bucket="bucket", Prefix="a/", PaginationConfig={})


def test_list_objects_empty_bucket_returns_empty_list(s3_client):
    s3_client.get_paginator.return_value.paginate.return_value = [{"KeyCount": 0}]

    assert s3.list_objects("bucket") == []


def test_list_objects_max_keys_limits_pagination(s3_client):
    paginator = s3_client.get_paginator.return_value
    paginator.paginate.return_value = [{"Contents": [_obj("a")]}]

    s3.list_objects("bucket", max_keys=5)

    paginator.paginate.assert_called_once_with(
        Bucket="bucket", Prefix="", PaginationConfig={"MaxItems": 5}
    )
