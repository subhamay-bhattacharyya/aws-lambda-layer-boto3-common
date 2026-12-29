import sys
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

import common.dynamodb.batch as batch
import common.dynamodb.tables as tables
import common.s3.objects as s3
import common.sqs.messages as sqs
from common.sns import publish as sns_publish

# common/sns/__init__.py re-exports the publish function under the same name as
# its submodule, so fetch the module itself to patch its client getter.
sns = sys.modules["common.sns.publish"]


# ---------- S3 ----------

def test_s3_put_object_without_content_type(monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(s3, "get_s3_client", lambda: client)

    s3.put_object("b", "k", b"data")

    client.put_object.assert_called_once_with(Bucket="b", Key="k", Body=b"data")


def test_s3_put_object_with_content_type(monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(s3, "get_s3_client", lambda: client)

    s3.put_object("b", "k", "text", content_type="text/plain")

    client.put_object.assert_called_once_with(
        Bucket="b", Key="k", Body="text", ContentType="text/plain"
    )


def test_s3_get_object_returns_bytes(monkeypatch):
    client = MagicMock()
    client.get_object.return_value = {"Body": MagicMock(read=MagicMock(return_value=b"abc"))}
    monkeypatch.setattr(s3, "get_s3_client", lambda: client)

    assert s3.get_object("b", "k") == b"abc"
    client.get_object.assert_called_once_with(Bucket="b", Key="k")


def test_s3_delete_object(monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(s3, "get_s3_client", lambda: client)

    s3.delete_object("b", "k")

    client.delete_object.assert_called_once_with(Bucket="b", Key="k")


# ---------- SNS ----------

def test_sns_publish_minimal_returns_message_id(monkeypatch):
    client = MagicMock()
    client.publish.return_value = {"MessageId": "m-1"}
    monkeypatch.setattr(sns, "get_sns_client", lambda: client)

    assert sns_publish("arn:topic", "hi") == "m-1"
    client.publish.assert_called_once_with(TopicArn="arn:topic", Message="hi")


def test_sns_publish_with_subject_and_attributes(monkeypatch):
    client = MagicMock()
    client.publish.return_value = {"MessageId": "m-2"}
    monkeypatch.setattr(sns, "get_sns_client", lambda: client)
    attrs = {"event": {"DataType": "String", "StringValue": "created"}}

    sns_publish("arn:topic", "hi", subject="S", attributes=attrs)

    client.publish.assert_called_once_with(
        TopicArn="arn:topic", Message="hi", Subject="S", MessageAttributes=attrs
    )


# ---------- SQS ----------

def test_sqs_send_message_returns_message_id(monkeypatch):
    client = MagicMock()
    client.send_message.return_value = {"MessageId": "s-1"}
    monkeypatch.setattr(sqs, "get_sqs_client", lambda: client)

    assert sqs.send_message("url", "body", delay_seconds=5) == "s-1"
    client.send_message.assert_called_once_with(
        QueueUrl="url", MessageBody="body", DelaySeconds=5
    )


def test_sqs_receive_messages_returns_list(monkeypatch):
    client = MagicMock()
    client.receive_message.return_value = {"Messages": [{"Body": "x"}]}
    monkeypatch.setattr(sqs, "get_sqs_client", lambda: client)

    assert sqs.receive_messages("url", max_messages=3, wait_time_seconds=2) == [{"Body": "x"}]
    client.receive_message.assert_called_once_with(
        QueueUrl="url", MaxNumberOfMessages=3, WaitTimeSeconds=2
    )


def test_sqs_receive_messages_empty(monkeypatch):
    client = MagicMock()
    client.receive_message.return_value = {}
    monkeypatch.setattr(sqs, "get_sqs_client", lambda: client)

    assert sqs.receive_messages("url") == []


def test_sqs_delete_message(monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(sqs, "get_sqs_client", lambda: client)

    sqs.delete_message("url", "rh")

    client.delete_message.assert_called_once_with(QueueUrl="url", ReceiptHandle="rh")


# ---------- DynamoDB tables ----------

@pytest.fixture
def table(monkeypatch):
    table = MagicMock()
    resource = MagicMock()
    resource.Table.return_value = table
    monkeypatch.setattr(tables, "get_dynamodb_resource", lambda: resource)
    return table


def test_tables_get_item_returns_item(table):
    table.get_item.return_value = {"Item": {"pk": "1"}}
    assert tables.get_item("t", {"pk": "1"}) == {"pk": "1"}


def test_tables_get_item_missing_returns_none(table):
    table.get_item.return_value = {}
    assert tables.get_item("t", {"pk": "1"}) is None


def test_tables_put_item(table):
    tables.put_item("t", {"pk": "1"})
    table.put_item.assert_called_once_with(Item={"pk": "1"})


def test_tables_update_item_builds_placeholders(table):
    table.update_item.return_value = {"Attributes": {"status": "done"}}

    result = tables.update_item("t", {"pk": "1"}, {"status": "done", "name": "n"})

    assert result == {"status": "done"}
    kwargs = table.update_item.call_args.kwargs
    assert kwargs["Key"] == {"pk": "1"}
    assert kwargs["UpdateExpression"] == "SET #status = :status, #name = :name"
    assert kwargs["ExpressionAttributeNames"] == {"#status": "status", "#name": "name"}
    assert kwargs["ExpressionAttributeValues"] == {":status": "done", ":name": "n"}
    assert kwargs["ReturnValues"] == "ALL_NEW"


def test_tables_query_returns_items(table):
    table.query.return_value = {"Items": [{"pk": "1"}], "LastEvaluatedKey": {"pk": "1"}}

    assert tables.query("t", "cond", Limit=1) == [{"pk": "1"}]
    table.query.assert_called_once_with(KeyConditionExpression="cond", Limit=1)


# ---------- DynamoDB batch ----------

@pytest.fixture
def batch_client(monkeypatch):
    client = MagicMock()
    resource = MagicMock()
    resource.meta.client = client
    monkeypatch.setattr(batch, "get_dynamodb_resource", lambda: resource)
    monkeypatch.setattr(batch.time, "sleep", lambda _s: None)
    return client


def test_batch_put_splits_into_chunks_of_25(batch_client):
    batch_client.batch_write_item.side_effect = lambda RequestItems: {
        "UnprocessedItems": {}
    }
    items = [{"pk": str(i)} for i in range(60)]

    batch.batch_put("t", items)

    assert batch_client.batch_write_item.call_count == 3
    sizes = [
        len(c.kwargs["RequestItems"]["t"])
        for c in batch_client.batch_write_item.call_args_list
    ]
    assert sizes == [25, 25, 10]


def test_batch_put_serializes_values(batch_client):
    batch_client.batch_write_item.return_value = {"UnprocessedItems": {}}

    batch.batch_put("t", [{"pk": "1", "amount": Decimal("1.5")}])

    sent = batch_client.batch_write_item.call_args.kwargs["RequestItems"]["t"]
    assert sent == [
        {"PutRequest": {"Item": {"pk": {"S": "1"}, "amount": {"N": "1.5"}}}}
    ]


def test_batch_put_retries_unprocessed_items(batch_client):
    pending = [{"PutRequest": {"Item": {"pk": {"S": "2"}}}}]
    batch_client.batch_write_item.side_effect = [
        {"UnprocessedItems": {"t": pending}},
        {"UnprocessedItems": {}},
    ]

    batch.batch_put("t", [{"pk": "1"}, {"pk": "2"}])

    assert batch_client.batch_write_item.call_count == 2
    retry_call = batch_client.batch_write_item.call_args_list[1]
    assert retry_call.kwargs["RequestItems"] == {"t": pending}


def test_batch_put_raises_after_max_attempts(batch_client):
    pending = [{"PutRequest": {"Item": {"pk": {"S": "1"}}}}]
    batch_client.batch_write_item.return_value = {"UnprocessedItems": {"t": pending}}

    with pytest.raises(RuntimeError, match="still unprocessed"):
        batch.batch_put("t", [{"pk": "1"}])

    assert batch_client.batch_write_item.call_count == batch.MAX_ATTEMPTS


def test_batch_delete_builds_delete_requests(batch_client):
    batch_client.batch_write_item.return_value = {"UnprocessedItems": {}}

    batch.batch_delete("t", [{"pk": "1"}])

    sent = batch_client.batch_write_item.call_args.kwargs["RequestItems"]["t"]
    assert sent == [{"DeleteRequest": {"Key": {"pk": {"S": "1"}}}}]


def test_batch_put_empty_makes_no_calls(batch_client):
    batch.batch_put("t", [])
    batch_client.batch_write_item.assert_not_called()
