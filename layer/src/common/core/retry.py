"""Shared botocore client configuration with retries."""

from botocore.config import Config

BOTO_CONFIG = Config(
    retries={"mode": "standard", "max_attempts": 5},
)
