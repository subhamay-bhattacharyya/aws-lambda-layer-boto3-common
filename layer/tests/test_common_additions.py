"""Tests for the DynamoDB, SQS, SNS and SES operations added on top of the basics."""

import json
from unittest.mock import MagicMock

import pytest

import common.dynamodb.tables as tables
import common.ses.email as ses_email
import common.sns.subscriptions as subscriptions
import common.sqs.messages as sqs
from common.ses import send_email, send_raw_email, send_templated_email
from common.sns import subscribe, unsubscribe


# ---------- DynamoDB ----------

@pytest.fixture
def table(monkeypatch):
    table = MagicMock()
    resource = MagicMock()
    resource.Table.return_value = table
    monkeypatch.setattr(tables, "get_dynamodb_resource", lambda: resource)
    return table


def test_delete_item(table):
    tables.delete_item("t", {"pk": "1"})
    table.delete_item.assert_called_once_with(Key={"pk": "1"})


def test_scan_returns_items(table):
    table.scan.return_value = {"Items": [{"pk": "1"}], "LastEvaluatedKey": {"pk": "1"}}

    assert tables.scan("t", Limit=1) == [{"pk": "1"}]
    table.scan.assert_called_once_with(Limit=1)


def test_scan_empty_table(table):
    table.scan.return_value = {"Items": []}
    assert tables.scan("t") == []


# ---------- SQS ----------

@pytest.fixture
def sqs_client(monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(sqs, "get_sqs_client", lambda: client)
    return client


def test_sqs_send_message_batch_passes_entries(sqs_client):
    entries = [{"Id": "1", "MessageBody": "a"}, {"Id": "2", "MessageBody": "b"}]
    sqs_client.send_message_batch.return_value = {"Successful": [{"Id": "1"}, {"Id": "2"}]}

    result = sqs.send_message_batch("url", entries)

    assert result["Successful"] == [{"Id": "1"}, {"Id": "2"}]
    sqs_client.send_message_batch.assert_called_once_with(QueueUrl="url", Entries=entries)


def test_sqs_delete_message_batch_passes_entries(sqs_client):
    entries = [{"Id": "1", "ReceiptHandle": "rh"}]
    sqs_client.delete_message_batch.return_value = {"Successful": [{"Id": "1"}]}

    sqs.delete_message_batch("url", entries)

    sqs_client.delete_message_batch.assert_called_once_with(QueueUrl="url", Entries=entries)


@pytest.mark.parametrize("count", [0, 11])
def test_sqs_batch_rejects_bad_sizes(sqs_client, count):
    entries = [{"Id": str(i), "MessageBody": "x"} for i in range(count)]

    with pytest.raises(ValueError, match="1-10"):
        sqs.send_message_batch("url", entries)
    with pytest.raises(ValueError, match="1-10"):
        sqs.delete_message_batch("url", entries)
    sqs_client.send_message_batch.assert_not_called()
    sqs_client.delete_message_batch.assert_not_called()


# ---------- SNS ----------

@pytest.fixture
def sns_client(monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(subscriptions, "get_sns_client", lambda: client)
    return client


def test_sns_subscribe_returns_arn(sns_client):
    sns_client.subscribe.return_value = {"SubscriptionArn": "arn:sub"}

    assert subscribe("arn:topic", "sqs", "arn:queue") == "arn:sub"
    sns_client.subscribe.assert_called_once_with(
        TopicArn="arn:topic", Protocol="sqs", Endpoint="arn:queue"
    )


def test_sns_subscribe_with_attributes(sns_client):
    sns_client.subscribe.return_value = {"SubscriptionArn": "arn:sub"}

    subscribe("arn:topic", "sqs", "arn:queue", attributes={"RawMessageDelivery": "true"})

    sns_client.subscribe.assert_called_once_with(
        TopicArn="arn:topic",
        Protocol="sqs",
        Endpoint="arn:queue",
        Attributes={"RawMessageDelivery": "true"},
    )


def test_sns_unsubscribe(sns_client):
    unsubscribe("arn:sub")
    sns_client.unsubscribe.assert_called_once_with(SubscriptionArn="arn:sub")


# ---------- SES ----------

@pytest.fixture
def ses_client(monkeypatch):
    client = MagicMock()
    client.send_email.return_value = {"MessageId": "e-1"}
    client.send_templated_email.return_value = {"MessageId": "t-1"}
    client.send_raw_email.return_value = {"MessageId": "r-1"}
    monkeypatch.setattr(ses_email, "get_ses_client", lambda: client)
    return client


def test_ses_send_email_text_only(ses_client):
    assert send_email("from@x.com", "to@x.com", "Hi", body_text="hello") == "e-1"

    ses_client.send_email.assert_called_once_with(
        Source="from@x.com",
        Destination={"ToAddresses": ["to@x.com"]},
        Message={
            "Subject": {"Data": "Hi", "Charset": "UTF-8"},
            "Body": {"Text": {"Data": "hello", "Charset": "UTF-8"}},
        },
    )


def test_ses_send_email_html_with_all_recipients(ses_client):
    send_email(
        "from@x.com",
        ["a@x.com", "b@x.com"],
        "Hi",
        body_html="<p>hi</p>",
        cc="c@x.com",
        bcc=["d@x.com"],
        reply_to="r@x.com",
        configuration_set="cfg",
    )

    kwargs = ses_client.send_email.call_args.kwargs
    assert kwargs["Destination"] == {
        "ToAddresses": ["a@x.com", "b@x.com"],
        "CcAddresses": ["c@x.com"],
        "BccAddresses": ["d@x.com"],
    }
    assert kwargs["Message"]["Body"] == {"Html": {"Data": "<p>hi</p>", "Charset": "UTF-8"}}
    assert kwargs["ReplyToAddresses"] == ["r@x.com"]
    assert kwargs["ConfigurationSetName"] == "cfg"


def test_ses_send_email_requires_a_body(ses_client):
    with pytest.raises(ValueError, match="body_text"):
        send_email("from@x.com", "to@x.com", "Hi")
    ses_client.send_email.assert_not_called()


def test_ses_send_templated_email_serializes_data(ses_client):
    result = send_templated_email(
        "from@x.com", "to@x.com", "welcome", {"name": "Ana"}, reply_to="r@x.com"
    )

    assert result == "t-1"
    kwargs = ses_client.send_templated_email.call_args.kwargs
    assert kwargs["Template"] == "welcome"
    assert json.loads(kwargs["TemplateData"]) == {"name": "Ana"}
    assert kwargs["ReplyToAddresses"] == ["r@x.com"]


def test_ses_send_raw_email(ses_client):
    assert send_raw_email(b"MIME-bytes", source="from@x.com", destinations=["to@x.com"]) == "r-1"

    ses_client.send_raw_email.assert_called_once_with(
        RawMessage={"Data": b"MIME-bytes"},
        Source="from@x.com",
        Destinations=["to@x.com"],
    )


def test_ses_send_raw_email_without_envelope(ses_client):
    send_raw_email(b"MIME-bytes")
    ses_client.send_raw_email.assert_called_once_with(RawMessage={"Data": b"MIME-bytes"})
