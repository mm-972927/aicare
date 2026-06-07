# app/aws/bedrock_agent.py
import json
import boto3
from app.config import settings
from app.aws.dynamodb_state import session_store

class BedrockKnowledgeCoordinator:
    def __init__(self):
        self.client = boto3.client('bedrock-runtime', region_name=settings.AWS_DEFAULT_REGION)
        self.model_id = settings.BEDROCK_MODEL_ID

    def generate_guardrailed_response(self, user_id: str, raw_user_prompt: str, verified_context_docs: str) -> str:
        """
        Generates contextual answers via Amazon Bedrock while enforcing deterministic safety bounds.
        """
        # Pull past turns dynamically out of DynamoDB to maintain session context
        chat_history = session_store.fetch_conversation_memory(user_id)
        
        system_instruction = (
            "You are the Blood Warriors Foundation AI Care Assistant. Answer queries regarding "
            "Thalassemia tracking, blood donation rules, or scheduling guidelines based ONLY on the verified context nodes below.\n"
            f"VERIFIED CONTEXT:\n{verified_context_docs}\n"
            "If the question cannot be answered by this context, reply with: 'Connecting you to a care coordinator.' "
            "Never hallucinate or offer custom prescription advice. Translate your response to the user's input language."
        )

        messages_payload = []
        for turn in chat_history:
            messages_payload.append({"role": turn["role"], "content": [{"type": "text", "text": turn["text"]}]})
        
        messages_payload.append({"role": "user", "content": [{"type": "text", "text": raw_user_prompt}]})

        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 500,
            "system": system_instruction,
            "messages": messages_payload,
            "temperature": 0.0 # Force deterministic logic execution
        })

        try:
            response = self.client.invoke_model(modelId=self.model_id, body=body)
            response_body = json.loads(response.get('body').read())
            assistant_reply = response_body['content'][0]['text']
            
            # Commit conversational updates back into DynamoDB storage tables
            session_store.append_chat_message(user_id, "user", raw_user_prompt)
            session_store.append_chat_message(user_id, "assistant", assistant_reply)
            
            return assistant_reply
        except Exception as e:
            return "Connecting you to a care coordinator."

bedrock_bot = BedrockKnowledgeCoordinator()