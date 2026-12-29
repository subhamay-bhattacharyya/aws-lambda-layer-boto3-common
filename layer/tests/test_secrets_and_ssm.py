"""Tests for the Secrets Manager and SSM Parameter Store helpers."""

import json
from unittest.mock import MagicMock

import pytest

import common.secretsmanager.secrets as secrets
import common.ssm.parameters as ssm


# ---------- Secrets Manager ----------

@pytest.fixture
def sm_client(monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(secrets, "get_secretsmanager_client", lambda: client)
    return client


def test_get_secret_string(sm_client):
    sm_client.get_secret_value.return_value = {"SecretString": "s3cr3t"}

    assert secrets.get_secret_string("my-secret") == "s3cr3t"
    sm_client.get_secret_value.assert_called_once_with(SecretId="my-secret")


def test_get_secret_string_with_version_stage(sm_client):
    sm_client.get_secret_value.return_value = {"SecretString": "old"}

    secrets.get_secret_string("my-secret", version_stage="AWSPREVIOUS")

    sm_client.get_secret_value.assert_called_once_with(
        SecretId="my-secret", VersionStage="AWSPREVIOUS"
    )


def test_get_secret_string_rejects_binary_secret(sm_client):
    sm_client.get_secret_value.return_value = {"SecretBinary": b"\x00"}

    with pytest.raises(ValueError, match="get_secret_binary"):
        secrets.get_secret_string("my-secret")


def test_get_secret_binary(sm_client):
    sm_client.get_secret_value.return_value = {"SecretBinary": b"\x01\x02"}

    assert secrets.get_secret_binary("my-secret") == b"\x01\x02"


def test_get_secret_binary_rejects_string_secret(sm_client):
    sm_client.get_secret_value.return_value = {"SecretString": "text"}

    with pytest.raises(ValueError, match="get_secret_string"):
        secrets.get_secret_binary("my-secret")


def test_get_secret_json_returns_dict(sm_client):
    sm_client.get_secret_value.return_value = {
        "SecretString": json.dumps({"username": "u", "password": "p"})
    }

    assert secrets.get_secret_json("db") == {"username": "u", "password": "p"}


def test_get_secret_json_rejects_non_object(sm_client):
    sm_client.get_secret_value.return_value = {"SecretString": json.dumps(["a"])}

    with pytest.raises(ValueError, match="JSON object"):
        secrets.get_secret_json("db")


def test_create_secret_stores_dict_as_json(sm_client):
    sm_client.create_secret.return_value = {"ARN": "arn:secret"}

    assert secrets.create_secret("db", {"k": "v"}, description="creds") == "arn:secret"

    kwargs = sm_client.create_secret.call_args.kwargs
    assert kwargs["Name"] == "db"
    assert json.loads(kwargs["SecretString"]) == {"k": "v"}
    assert kwargs["Description"] == "creds"


def test_create_secret_stores_string_as_is(sm_client):
    sm_client.create_secret.return_value = {"ARN": "arn:secret"}

    secrets.create_secret("token", "abc")

    sm_client.create_secret.assert_called_once_with(Name="token", SecretString="abc")


def test_put_secret_value_returns_version_id(sm_client):
    sm_client.put_secret_value.return_value = {"VersionId": "v2"}

    assert secrets.put_secret_value("token", "new") == "v2"
    sm_client.put_secret_value.assert_called_once_with(SecretId="token", SecretString="new")


def test_delete_secret_uses_recovery_window(sm_client):
    secrets.delete_secret("token", recovery_window_days=14)
    sm_client.delete_secret.assert_called_once_with(SecretId="token", RecoveryWindowInDays=14)


@pytest.mark.parametrize("days", [0, 6, 31])
def test_delete_secret_rejects_out_of_range_window(sm_client, days):
    with pytest.raises(ValueError, match="between 7 and 30"):
        secrets.delete_secret("token", recovery_window_days=days)
    sm_client.delete_secret.assert_not_called()


# ---------- SSM Parameter Store ----------

@pytest.fixture
def ssm_client(monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(ssm, "get_ssm_client", lambda: client)
    return client


def test_get_parameter_decrypts_by_default(ssm_client):
    ssm_client.get_parameter.return_value = {"Parameter": {"Name": "/a", "Value": "1"}}

    assert ssm.get_parameter("/a") == "1"
    ssm_client.get_parameter.assert_called_once_with(Name="/a", WithDecryption=True)


def test_get_parameter_without_decryption(ssm_client):
    ssm_client.get_parameter.return_value = {"Parameter": {"Name": "/a", "Value": "1"}}

    ssm.get_parameter("/a", decrypt=False)

    ssm_client.get_parameter.assert_called_once_with(Name="/a", WithDecryption=False)


def test_get_parameters_returns_dict(ssm_client):
    ssm_client.get_parameters.return_value = {
        "Parameters": [{"Name": "/a", "Value": "1"}, {"Name": "/b", "Value": "2"}],
        "InvalidParameters": [],
    }

    assert ssm.get_parameters(["/a", "/b"]) == {"/a": "1", "/b": "2"}


def test_get_parameters_batches_by_ten(ssm_client):
    names = [f"/p{i}" for i in range(23)]
    ssm_client.get_parameters.side_effect = lambda Names, WithDecryption: {
        "Parameters": [{"Name": n, "Value": n.upper()} for n in Names],
        "InvalidParameters": [],
    }

    result = ssm.get_parameters(names)

    assert ssm_client.get_parameters.call_count == 3
    sizes = [len(c.kwargs["Names"]) for c in ssm_client.get_parameters.call_args_list]
    assert sizes == [10, 10, 3]
    assert len(result) == 23


def test_get_parameters_raises_on_invalid_names(ssm_client):
    ssm_client.get_parameters.return_value = {
        "Parameters": [{"Name": "/a", "Value": "1"}],
        "InvalidParameters": ["/typo"],
    }

    with pytest.raises(ValueError, match="/typo"):
        ssm.get_parameters(["/a", "/typo"])


def test_get_parameters_by_path_follows_pages(ssm_client):
    paginator = MagicMock()
    paginator.paginate.return_value = [
        {"Parameters": [{"Name": "/app/a", "Value": "1"}]},
        {"Parameters": [{"Name": "/app/b", "Value": "2"}]},
    ]
    ssm_client.get_paginator.return_value = paginator

    result = ssm.get_parameters_by_path("/app")

    assert result == {"/app/a": "1", "/app/b": "2"}
    ssm_client.get_paginator.assert_called_once_with("get_parameters_by_path")
    paginator.paginate.assert_called_once_with(Path="/app", Recursive=True, WithDecryption=True)


def test_put_parameter_plain_string(ssm_client):
    ssm_client.put_parameter.return_value = {"Version": 1}

    assert ssm.put_parameter("/a", "1") == 1
    ssm_client.put_parameter.assert_called_once_with(
        Name="/a", Value="1", Type="String", Overwrite=False
    )


def test_put_parameter_secure_with_description_and_overwrite(ssm_client):
    ssm_client.put_parameter.return_value = {"Version": 4}

    assert ssm.put_parameter("/a", "pw", secure=True, description="db", overwrite=True) == 4
    ssm_client.put_parameter.assert_called_once_with(
        Name="/a",
        Value="pw",
        Type="SecureString",
        Overwrite=True,
        Description="db",
    )


def test_delete_parameter(ssm_client):
    ssm.delete_parameter("/a")
    ssm_client.delete_parameter.assert_called_once_with(Name="/a")
