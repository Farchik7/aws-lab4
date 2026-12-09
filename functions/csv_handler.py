import csv
import io
import json
import os
from common_logic import parse_s3_event, download_file_content, process_normalized_records


def lambda_handler(event, context):
    print(json.dumps({"level": "INFO", "raw_event": event}))
    use_atomic = os.environ.get("USE_ATOMIC", "true").lower() == "true"
    results = []
    for meta in parse_s3_event(event):
        content = download_file_content(meta["bucket"], meta["key"])
        reader = csv.DictReader(io.StringIO(content))
        data = [{"id": r["id"], "name": r["name"], "value": int(r["value"])} for r in reader]
        results.append(process_normalized_records(data, meta, use_atomic=use_atomic))
    return {"processed": len(results), "results": results}
