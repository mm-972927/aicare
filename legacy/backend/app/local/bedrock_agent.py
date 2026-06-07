# app/aws/bedrock_agent.py
import json
from app.config import settings
from app.local.mock_providers import local_hub # Safely handles local routing

class BedrockAgentClient:
    def __init__(self):
        self.run_mode = settings.RUN_MODE.upper()
        self.client = None
        
        # Only initialize boto3 runtime client if explicitly requested by cloud staging environment
        if self.run_mode == "AWS":
            import boto3
            self.client = boto3.client("bedrock-runtime", region_name=settings.AWS_REGION)

    def generate_care_response(self, prompt: str, session_id: str) -> str:
        """
        Routes text requests to Amazon Bedrock (Claude 3) or falls back 
        to a responsive localized rules engine inside app/local/.
        """
        if self.run_mode != "AWS":
            return local_hub.generate_local_llm_response(prompt, session_id)
            
        # Production Active Cloud Execution Flow
        try:
            body = json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 500,
                "messages": [{"role": "user", "content": prompt}]
            })
            response = self.client.invoke_model(
                modelId="anthropic.claude-3-haiku-20240307-v1:0",
                contentType="application/json",
                accept="application/json",
                body=body
            )
            response_body = json.loads(response.get("body").read())
            return response_body["content"][0]["text"]
        except Exception as e:
            # Fall back to local rules framework if cloud network fails or is choked
            return local_hub.generate_local_llm_response(prompt, session_id)

# Expose singleton client interface instance
bedrock_agent = BedrockAgentClient()