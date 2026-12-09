import sys
import os
from unittest.mock import MagicMock
from botocore.exceptions import ClientError

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../layer/python")))
from common_logic import parse_s3_event, process_normalized_records


def test_parse_single_record():
    sample_event = {
        "Records": [
            {
                "eventTime": "2026-12-09T20:37:15.608Z",
                "s3": {
                    "bucket": {"name": "lab4-farbatiuk"},
                    "object": {
                        "key": "incoming/test%2Bfile.json",
                        "size": 75,
                        "eTag": '"64cda7bd823d6b803aa0e143ae3a512c"'
                    }
                }
            }
        ]
    }
    parsed = parse_s3_event(sample_event)
    assert len(parsed) == 1
    assert parsed[0]["bucket"] == "lab4-farbatiuk"
    assert parsed[0]["key"] == "incoming/test+file.json"
    assert parsed[0]["version"] == "64cda7bd823d6b803aa0e143ae3a512c"
    assert parsed[0]["size"] == 75
    assert parsed[0]["event_time"] == "2026-12-09T20:37:15.608Z"


def test_parse_multiple_records():
    multi_event = {
        "Records": [
            {"s3": {"bucket": {"name": "b1"}, "object": {"key": "incoming/1.json", "eTag": "e1"}}},
            {"s3": {"bucket": {"name": "b1"}, "object": {"key": "incoming/2.json", "versionId": "v2"}}}
        ]
    }
    parsed = parse_s3_event(multi_event)
    assert len(parsed) == 2
    assert parsed[0]["version"] == "e1"
    assert parsed[1]["version"] == "v2"


def test_idempotency_duplicate_skipped():
    mock_table = MagicMock()
    error_response = {"Error": {"Code": "ConditionalCheckFailedException", "Message": "Exists"}}
    mock_table.put_item.side_effect = ClientError(error_response, "PutItem")

    meta = {"bucket": "lab4-farbatiuk", "key": "incoming/test2.json", "version": "abc123"}
    records = [{"id": "1", "name": "Test", "value": 10}]

    res = process_normalized_records(records, meta, table_override=mock_table)
    assert res["status"] == "skipped"
    assert mock_table.put_item.call_count == 1
    mock_table.update_item.assert_not_called()
