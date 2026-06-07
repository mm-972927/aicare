# app/aws/kinesis_stream.py
import json
from datetime import datetime
from app.config import settings
from app.local.mock_providers import local_hub

class KinesisTelemetryClient:
    def __init__(self):
        self.run_mode = settings.RUN_MODE.upper()
        self.client = None
        if self.run_mode == "AWS":
            import boto3
            self.client = boto3.client("kinesis", region_name=settings.AWS_REGION)

    def log_interaction_event(self, user_id: str, event_type: str, status_payload: dict):
        if self.run_mode != "AWS":
            local_hub.log_local_telemetry(user_id, event_type, status_payload)
            return
            
        try:
            record = {"timestamp": datetime.utcnow().isoformat(), "user_id": user_id, "event_type": event_type, "metadata": status_payload}
            self.client.put_record(StreamName="blood-warriors-telemetry-stream", Data=json.dumps(record), PartitionKey=user_id)
        except Exception:
            local_hub.log_local_telemetry(user_id, event_type, status_payload)

telemetry_stream = KinesisTelemetryClient()