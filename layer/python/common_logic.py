import os
import json
import time
import urllib.parse
import boto3
from botocore.exceptions import ClientError

s3_client = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")


def parse_s3_event(event: dict) -> list[dict]:
    """Частина B.3-B.4: обробка масиву Records та відокремлення парсингу від бізнес-логіки."""
    parsed = []
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
        version = record["s3"]["object"].get("versionId") or record["s3"]["object"].get("eTag", "").strip('"')
        size = record["s3"]["object"].get("size", 0)
        event_time = record.get("eventTime", "")
        parsed.append({
            "bucket": bucket,
            "key": key,
            "version": version,
            "size": size,
            "event_time": event_time,
        })
    return parsed


def download_file_content(bucket: str, key: str) -> str:
    resp = s3_client.get_object(Bucket=bucket, Key=key)
    return resp["Body"].read().decode("utf-8")


def process_normalized_records(records: list[dict], meta: dict, use_atomic: bool = True, table_override=None):
    """Бізнес-логіка: ідемпотентність, запис нормалізованих елементів та атомарний лічильник."""
    table = table_override if table_override is not None else dynamodb.Table(os.environ["TABLE_NAME"])
    now = int(time.time())
    expires = now + 86400 * 3  # TTL 3 доби
    idem_key = f"{meta['bucket']}/{meta['key']}#{meta['version']}"

    # 1. Ідемпотентність через умовний запис (розділ 4.3)
    try:
        table.put_item(
            Item={"PK": f"IDEMP#{idem_key}", "processedAt": now, "ttl": expires},
            ConditionExpression="attribute_not_exists(PK)",
        )
    except ClientError as e:
        if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
        print(json.dumps({"level": "INFO", "msg": "duplicate, skipped", "key": idem_key}))
        return {"status": "skipped", "key": idem_key}

    # 2. Запис елементів у єдиному форматі + оновлення лічильника (розділ 4.4)
    for item in records:
        if str(item.get("id")) == "ERROR":
            raise ValueError(f"Simulated failure for {meta['key']}")

        table.put_item(
            Item={
                "PK": f"REC#{item['id']}",
                "name": str(item["name"]),
                "value": int(item["value"]),
                "sourceFile": meta["key"],
                "updatedAt": now,
            }
        )

        if use_atomic:
            table.update_item(
                Key={"PK": "STAT#total_processed"},
                UpdateExpression="ADD total_count :one SET updatedAt = :now",
                ExpressionAttributeValues={":one": 1, ":now": now},
            )
        else:
            # Наївний read-modify-write для експерименту втрати оновлень
            resp = table.get_item(Key={"PK": "STAT#total_processed_naive"})
            current = resp.get("Item", {}).get("total_count", 0)
            time.sleep(0.15)
            table.put_item(
                Item={
                    "PK": "STAT#total_processed_naive",
                    "total_count": current + 1,
                    "updatedAt": now,
                }
            )

    print(json.dumps({"level": "INFO", "msg": "processed", "key": idem_key, "items": len(records)}))
    return {"status": "processed", "items": len(records)}
