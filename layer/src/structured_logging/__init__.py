"""Structured JSON logging on AWS Powertools, packaged as a Lambda layer.

Typical use in a function:

    from structured_logging import inject_lambda_context, logger

    @inject_lambda_context
    def handler(event, context):
        logger.info("processing", extra={"orderId": 7})

Importing this package does not create any AWS clients.
"""

__version__ = "0.1.0"

from .formatter import StructuredLogFormatter
from .logger import SAMPLE_RATE, SERVICE_NAME, inject_lambda_context, logger
from .utils import get_env_var_or_raise

__all__ = [
    "StructuredLogFormatter",
    "SAMPLE_RATE",
    "SERVICE_NAME",
    "get_env_var_or_raise",
    "inject_lambda_context",
    "logger",
]
