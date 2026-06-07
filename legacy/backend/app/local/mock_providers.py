# app/local/mock_providers.py
import json
from datetime import datetime

class LocalMockProviders:
    def __init__(self):
        self.local_log_file = "local_kinesis_telemetry.jsonl"
        self.memory_cache = {}

    def generate_local_llm_response(self, prompt: str, session_id: str) -> str:
        """Simulates response templates for care coordination queries entirely offline."""
        prompt_lower = prompt.lower()
        
        # Simple local keyword routing rules engine
        if "eligible" in prompt_lower or "donation interval" in prompt_lower:
            return (
                "[LOCAL MOCK ASSISTANT]: According to guidelines, whole blood donors must wait a minimum of "
                "56 days between donations, and female donors are advised to wait up to 90 days. "
                "Checking current profile status... Approved for standard scheduling."
            )
        elif "emergency" in prompt_lower or "critical" in prompt_lower:
            return (
                "[LOCAL MOCK ASSISTANT]: High priority alert detected. Care coordination engine has "
                "unlocked emergency radius expanding rules. Re-ranking donor pool matching proximity vector index..."
            )
        
        # Generic fallback template response
        return (
            f"[LOCAL MOCK ASSISTANT]: Request processed successfully for session '{session_id}'. "
            f"System is running in local offline simulation mode. Query received: '{prompt[:60]}...'"
        )

    def fallback_ranker(self, distance_km: float, calls_to_donations_ratio: float, donor_type: str) -> float:
        """Computes localized donor matching probability mathematically without AWS SageMaker."""
        base_scores = {"Regular Donor": 0.85, "Emergency Donor": 0.95, "One-Time Donor": 0.60}
        prob = base_scores.get(donor_type, 0.50)
        
        prob -= (distance_km * 0.015)
        if calls_to_donations_ratio > 1.0:
            prob -= (min(calls_to_donations_ratio, 10.0) * 0.04)
            
        return max(0.05, min(prob, 0.99))

    def log_local_telemetry(self, user_id: str, event_type: str, status_payload: dict):
        """Appends notification events to a local JSONL audit trail without AWS Kinesis."""
        record = {
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": user_id,
            "event_type": event_type,
            "metadata": status_payload
        }
        with open(self.local_log_file, "a") as f:
            f.write(json.dumps(record) + "\n")

    def save_local_state(self, session_id: str, history: list):
        """Saves assistant session chat context to RAM instead of AWS DynamoDB."""
        self.memory_cache[session_id] = history

    def fetch_local_state(self, session_id: str) -> list:
        """Retrieves assistant session chat context from RAM."""
        return self.memory_cache.get(session_id, [])

# Export unified local provider singleton
local_hub = LocalMockProviders()