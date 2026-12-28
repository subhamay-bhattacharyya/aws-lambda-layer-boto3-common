import logging

from structured_logging.formatter import (
    StructuredLogFormatter,
    _strip_none,
    format_timestamp,
    xray_root_trace_id,
)


def test_format_timestamp_uses_utc_and_milliseconds():
    # 2026-01-02T03:04:05.678Z
    epoch = 1767323045.678
    assert format_timestamp(epoch) == "2026-01-02T03:04:05.678Z"


def test_xray_root_trace_id_extracts_root(monkeypatch):
    monkeypatch.setenv("_X_AMZN_TRACE_ID", "Root=1-abc-def;Parent=123;Sampled=1")
    assert xray_root_trace_id() == "1-abc-def"


def test_xray_root_trace_id_none_when_unset(monkeypatch):
    monkeypatch.delenv("_X_AMZN_TRACE_ID", raising=False)
    assert xray_root_trace_id() is None


def test_xray_root_trace_id_none_when_no_root(monkeypatch):
    monkeypatch.setenv("_X_AMZN_TRACE_ID", "Parent=123;Sampled=1")
    assert xray_root_trace_id() is None


def test_strip_none_removes_nested_none_values():
    value = {"a": 1, "b": None, "c": {"d": None, "e": "x"}}
    assert _strip_none(value) == {"a": 1, "c": {"e": "x"}}


def _record(message="hello", **extra):
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=message,
        args=None,
        exc_info=None,
    )
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def test_formatter_builds_nested_structure(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "devl")
    monkeypatch.setenv("AWS_REGION", "us-east-1")
    monkeypatch.setenv("_X_AMZN_TRACE_ID", "Root=1-abc-def;Parent=1")

    formatter = StructuredLogFormatter(xray_trace_id=None)
    record = _record(
        function_name="my-fn",
        function_arn="arn:aws:lambda:us-east-1:123:function:my-fn",
        function_memory_size=256,
        function_version="7",
        function_request_id="req-1",
        cold_start=True,
        sampling_rate=0.1,
        service="svc",
        order_id=42,
    )

    out = formatter._extract_log_keys(log_record=record)

    assert out["service"] == "svc"
    assert out["logLevel"] == "INFO"
    assert out["environment"] == "devl"
    assert out["awsRegion"] == "us-east-1"
    assert out["correlationIds"] == {"awsRequestId": "req-1", "xRayTraceId": "1-abc-def"}
    assert out["lambdaFunction"] == {
        "name": "my-fn",
        "arn": "arn:aws:lambda:us-east-1:123:function:my-fn",
        "memoryLimitInMB": 256,
        "version": "7",
        "coldStart": True,
    }
    assert out["logger"] == {"sampleRateValue": 0.1}
    assert out["timestamp"].endswith("Z")
    # Extra attributes are merged at the top level, consumed keys are not copied.
    assert out["order_id"] == 42
    assert "function_name" not in out
    assert "sampling_rate" not in out


def test_formatter_drops_missing_values(monkeypatch):
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    monkeypatch.delenv("AWS_REGION", raising=False)
    monkeypatch.delenv("_X_AMZN_TRACE_ID", raising=False)

    formatter = StructuredLogFormatter(xray_trace_id=None)
    out = formatter._extract_log_keys(log_record=_record())

    assert "environment" not in out
    assert "awsRegion" not in out
    assert out["correlationIds"] == {}
    assert out["lambdaFunction"] == {}
