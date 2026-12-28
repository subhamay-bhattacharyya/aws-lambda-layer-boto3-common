import pytest

from structured_logging.utils import get_env_var_or_raise


def test_returns_value_when_set(monkeypatch):
    monkeypatch.setenv("MY_SETTING", "abc")
    assert get_env_var_or_raise("MY_SETTING") == "abc"


def test_raises_when_missing(monkeypatch):
    monkeypatch.delenv("MY_SETTING", raising=False)
    with pytest.raises(ValueError, match="MY_SETTING"):
        get_env_var_or_raise("MY_SETTING")


def test_raises_when_empty(monkeypatch):
    monkeypatch.setenv("MY_SETTING", "")
    with pytest.raises(ValueError, match="MY_SETTING"):
        get_env_var_or_raise("MY_SETTING")
