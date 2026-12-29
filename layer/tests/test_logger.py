from types import SimpleNamespace
from unittest.mock import MagicMock

from structured_logging import inject_lambda_context, logger
from structured_logging.logger import SAMPLE_RATE, SERVICE_NAME


def test_defaults():
    assert SAMPLE_RATE == 0.1
    assert SERVICE_NAME == "structured-logging"
    assert logger.service == SERVICE_NAME


def _context(version="7"):
    return SimpleNamespace(
        function_name="my-fn",
        memory_limit_in_mb=256,
        invoked_function_arn="arn:aws:lambda:us-east-1:123:function:my-fn",
        aws_request_id="req-1",
        function_version=version,
    )


def test_inject_lambda_context_calls_handler_and_returns_result():
    handler = MagicMock(return_value={"ok": True})
    wrapped = inject_lambda_context(handler)

    result = wrapped({"k": "v"}, _context())

    assert result == {"ok": True}
    handler.assert_called_once()


def test_inject_lambda_context_adds_function_version(monkeypatch):
    append_keys = MagicMock()
    monkeypatch.setattr(logger, "append_keys", append_keys)

    wrapped = inject_lambda_context(lambda event, context: None)
    wrapped({}, _context(version="42"))

    # Powertools also calls append_keys itself, so check the call was made rather than the last one.
    append_keys.assert_any_call(function_version="42")


def test_inject_lambda_context_preserves_handler_name():
    def my_handler(event, context):
        return None

    assert inject_lambda_context(my_handler).__name__ == "my_handler"
