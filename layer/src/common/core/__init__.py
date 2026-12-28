"""Shared boto3 helpers for AWS Lambda functions.

Import from the service modules directly, for example:

    from common.s3.objects import put_object
    from common.dynamodb.tables import get_item

Nothing is re-exported here, so importing a single helper does not load every client.
"""

__version__ = "0.1.0"
