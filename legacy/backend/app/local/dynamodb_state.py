# app/aws/dynamodb_state.py
from app.config import settings
from app.local.mock_providers import local_hub

class DynamoDBStateManager:
    def __init__(self):
        self.run_mode = settings.RUN_MODE.upper()
        self.table = None
        if self.run_mode == "AWS":
            import boto3
            db_resource = boto3.resource("dynamodb", region_name=settings.AWS_REGION)
            self.table = db_resource.Table("BloodWarriorsChatState")

    def save_session_state(self, session_id: str, historical_context: list):
        if self.run_mode != "AWS":
            local_hub.save_local_state(session_id, historical_context)
            return
        try:
            self.table.put_item(Item={"session_id": session_id, "history": historical_context})
        except Exception:
            local_hub.save_local_state(session_id, historical_context)

    def fetch_session_state(self, session_id: str) -> list:
        if self.run_mode != "AWS":
            return local_hub.fetch_local_state(session_id)
        try:
            response = self.table.get_item(Key={"session_id": session_id})
            return response.get("Item", {}).get("history", [])
        except Exception:
            return local_hub.fetch_local_state(session_id)

dynamodb_state_manager = DynamoDBStateManager()