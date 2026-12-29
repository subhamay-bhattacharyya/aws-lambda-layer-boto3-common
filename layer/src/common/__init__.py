"""Common helpers shared across Lambda functions (boto3 layer).

Import the service subpackage you need, for example:

    from common.s3 import put_object
    from common.dynamodb import get_item

Subpackages are not imported here, so importing "common" alone does not load boto3 clients.
"""

__version__ = "0.1.0"

__all__ = ["core", "dynamodb", "s3", "secretsmanager", "ses", "sns", "sqs", "ssm"]
