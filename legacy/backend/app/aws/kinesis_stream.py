# app/aws/kinesis_stream.py
import json
from datetime import date
from app.config import settings

class KinesisTelemetryProducer:
    def __init__(self):
        if settings.RUN_MODE == "AWS":
            import boto3
            self.client = boto3.client('kinesis', region_name=settings.AWS_DEFAULT_REGION)
        self.stream_name = settings.KINESIS_STREAM_NAME

    def log_interaction_event(self, user_id: str, event_type: str, status_payload: dict):
        payload = {
            "user_id": user_id,
            "event_type": event_type,
            "metadata": status_payload,
            "ingested_at": str(date.today())
        }
        
        if settings.RUN_MODE == "LOCAL":
            # Simulate real-time streaming ingestion by appending to a local text log file
            print(f"[LOCAL KINESIS STREAM] Logging telemetry event for user {user_id}: {event_type}")
            with open("local_kinesis_telemetry.jsonl", "a") as f:
                f.write(json.dumps(payload) + "\n")
            return

        try:
            self.client.put_record(
                StreamName=self.stream_name,
                Data=json.dumps(payload),
                PartitionKey=user_id
            )
        except Exception as e:
            print(f"[-] Kinesis upload failure: {str(e)}")

telemetry_stream = KinesisTelemetryProducer()