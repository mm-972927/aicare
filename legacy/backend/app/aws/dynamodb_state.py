# app/aws/dynamodb_state.py
from datetime import datetime
from app.config import settings

# Global dictionary to act as an in-memory DynamoDB replacement for local testing
LOCAL_DYNAMODB_MEMORY = {}

class DynamoDBSessionStore:
    def __init__(self):
        if settings.RUN_MODE == "AWS":
            import boto3
            self.db = boto3.resource('dynamodb', region_name=settings.AWS_DEFAULT_REGION)
            self.table = self.db.Table(settings.DYNAMODB_TABLE_NAME)

    def fetch_conversation_memory(self, user_id: str, lookback_turns: int = 6) -> list:
        if settings.RUN_MODE == "LOCAL":
            return LOCAL_DYNAMODB_MEMORY.get(user_id, [])[-lookback_turns:]
            
        try:
            response = self.table.get_item(Key={"user_id": user_id})
            if "Item" in response:
                return response["Item"].get("history", [])[-lookback_turns:]
        except Exception as err:
            print(f"[-] DynamoDB Query Failure: {str(err)}")
        return []

    def append_chat_message(self, user_id: str, role: str, message_content: str):
        if settings.RUN_MODE == "LOCAL":
            if user_id not in LOCAL_DYNAMODB_MEMORY:
                LOCAL_DYNAMODB_MEMORY[user_id] = []
            LOCAL_DYNAMODB_MEMORY[user_id].append({
                "role": role, "text": message_content, "timestamp": datetime.utcnow().isoformat()
            })
            print(f"[LOCAL DYNAMODB] Message added for {user_id}. Total history turns: {len(LOCAL_DYNAMODB_MEMORY[user_id])}")
            return

        history_entry = {"role": role, "text": message_content, "timestamp": datetime.utcnow().isoformat()}
        try:
            self.table.update_item(
                Key={"user_id": user_id},
                UpdateExpression="SET history = list_append(if_not_exists(history, :empty_list), :new_msg)",
                ExpressionAttributeValues={":empty_list": [], ":new_msg": [history_entry]}
            )
        except Exception as err:
            print(f"[-] DynamoDB Update Error: {str(err)}")

session_store = DynamoDBSessionStore()