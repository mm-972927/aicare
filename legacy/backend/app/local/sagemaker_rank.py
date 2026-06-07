# app/aws/sagemaker_rank.py
import json
from app.config import settings
from app.local.mock_providers import local_hub # Import from our new local folder

class SageMakerRankerClient:
    def __init__(self):
        self.run_mode = settings.RUN_MODE.upper()
        self.client = None
        
        if self.run_mode == "AWS":
            import boto3
            self.client = boto3.client("sagemaker-runtime", region_name=settings.AWS_REGION)

    def score_donor_conversion_probability(self, distance_km: float, calls_to_donations_ratio: float, donor_type: str) -> float:
        # If running locally, instantly route to the local folder implementation
        if self.run_mode != "AWS":
            return local_hub.fallback_ranker(distance_km, calls_to_donations_ratio, donor_type)
            
        # Production AWS Cloud Pipeline
        try:
            payload = {"distance_km": distance_km, "calls_to_donations_ratio": calls_to_donations_ratio, "donor_type": donor_type}
            response = self.client.invoke_endpoint(
                EndpointName="blood-warriors-ranker-prod",
                ContentType="application/json",
                Body=json.dumps(payload)
            )
            result = json.loads(response["Body"].read().decode())
            return float(result.get("score", 0.5))
        except Exception:
            return local_hub.fallback_ranker(distance_km, calls_to_donations_ratio, donor_type)

sagemaker_ranker = SageMakerRankerClient()