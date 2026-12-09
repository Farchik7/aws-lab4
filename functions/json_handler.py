import json
import os
from common_logic import parse_s3_event, download_file_content, process_normalized_records


def lambda_handler(event, context):
    print(json.dumps({"level": "INFO", "raw_event": event}))
    use_atomic = os.environ.get("USE_ATOMIC", "true").lower() == "true"
    results = []
    for meta in parse_s3_event(event):
        content = download_file_content(meta["bucket"], meta["key"])
        data = json.loads(content)
        results.append(process_normalized_records(data, meta, use_atomic=use_atomic))
    return {"processed": len(results), "results": results}
