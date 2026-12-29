"""Cached boto3 client factories shared by all helper modules.

Clients are created once per Lambda execution environment and reused across
invocations. Import the getter you need, for example:

    from common.core.clients import get_s3_client
"""

from functools import lru_cache

import boto3

from common.core.retry import BOTO_CONFIG


@lru_cache(maxsize=None)
def get_s3_client():
    """Return a cached boto3 S3 client for this execution environment."""
    return boto3.client("s3", config=BOTO_CONFIG)


@lru_cache(maxsize=None)
def get_dynamodb_resource():
    """Return a cached boto3 DynamoDB resource for this execution environment."""
    return boto3.resource("dynamodb", config=BOTO_CONFIG)


@lru_cache(maxsize=None)
def get_sns_client():
    """Return a cached boto3 SNS client for this execution environment."""
    return boto3.client("sns", config=BOTO_CONFIG)


@lru_cache(maxsize=None)
def get_sqs_client():
    """Return a cached boto3 SQS client for this execution environment."""
    return boto3.client("sqs", config=BOTO_CONFIG)


@lru_cache(maxsize=None)
def get_ses_client():
    """Return a cached boto3 SES (v1) client for this execution environment."""
    return boto3.client("ses", config=BOTO_CONFIG)


@lru_cache(maxsize=None)
def get_secretsmanager_client():
    """Return a cached boto3 Secrets Manager client for this execution environment."""
    return boto3.client("secretsmanager", config=BOTO_CONFIG)


@lru_cache(maxsize=None)
def get_ssm_client():
    """Return a cached boto3 SSM (Parameter Store) client for this execution environment."""
    return boto3.client("ssm", config=BOTO_CONFIG)
