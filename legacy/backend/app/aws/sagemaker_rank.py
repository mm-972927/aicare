# app/aws/sagemaker_rank.py
import math
from app.config import settings

class SageMakerInferenceClient:
    def __init__(self):
        if settings.RUN_MODE == "AWS":
            import boto3
            self.runtime = boto3.client('sagemaker-runtime', region_name=settings.AWS_DEFAULT_REGION)
        self.endpoint_name = settings.SAGEMAKER_ENDPOINT_NAME

    def score_donor_conversion_probability(self, distance_km: float, calls_to_donations_ratio: float, donor_type: str) -> float:
        if settings.RUN_MODE == "LOCAL":
            # Direct execution fallback of our mathematical scoring equation
            # Decreases probability based on physical distance and high donor call fatigue ratios
            base_log_odds = 1.5 - (0.05 * distance_km) - (1.2 * calls_to_donations_ratio)
            if donor_type == "Regular Donor":
                base_log_odds += 0.8
                
            # Sigmoid conversion function
            probability = 1.0 / (1.0 + math.exp(-base_log_odds))
            return round(probability, 4)

        # Standard cloud execution pathway
        import json
        feature_vector = {"features": [distance_km, calls_to_donations_ratio, 1.0 if donor_type == "Regular Donor" else 0.0]}
        try:
            response = self.runtime.invoke_endpoint(
                EndpointName=self.endpoint_name, ContentType="application/json", Body=json.dumps(feature_vector)
            )
            prediction_output = json.loads(response['Body'].read().decode('utf-8'))
            return float(prediction_output.get("predicted_probability", 0.5))
        except Exception:
            return 0.5

sagemaker_ranker = SageMakerInferenceClient()