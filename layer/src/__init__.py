"""Source packages for the boto3 common and structured logging Lambda layer.

Subpackages:

    structured_logging  Structured JSON logging on AWS Lambda Powertools
    common              Shared boto3 helpers (core, dynamodb, s3, sns, sqs)

Importing this package does not import either subpackage.
"""

__version__ = "0.1.0"

__all__ = ["common", "structured_logging"]
