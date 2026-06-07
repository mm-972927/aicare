# app/config.py
import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "Blood Warriors Autonomous Core"
    DEBUG: bool = True
    RUN_MODE: str = os.getenv("RUN_MODE", "LOCAL") # Default to local fallback mode
    
    AWS_DEFAULT_REGION: str = os.getenv("AWS_DEFAULT_REGION", "ap-south-1")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./blood_warriors_local.db")
    
    KINESIS_STREAM_NAME: str = os.getenv("KINESIS_STREAM_NAME", "mock-stream")
    DYNAMODB_TABLE_NAME: str = os.getenv("DYNAMODB_TABLE_NAME", "mock-table")
    SAGEMAKER_ENDPOINT_NAME: str = os.getenv("SAGEMAKER_ENDPOINT_NAME", "mock-endpoint")
    BEDROCK_MODEL_ID: str = os.getenv("BEDROCK_MODEL_ID", "mock-model")

    class Config:
        env_file = ".env"

settings = Settings()