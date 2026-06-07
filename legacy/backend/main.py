# # main.py
# from fastapi import FastAPI
# from fastapi.middleware.cors import CORSMiddleware
# from app.database import engine, Base
# from app.routers import users, coordination, analytics

# # Generate local schema definitions if running on a prototyping instance
# Base.metadata.create_all(bind=engine)

# app = FastAPI(
#     title="Blood Warriors Autonomous AWS Network Layer",
#     description="Event-Driven Asynchronous Engine linked into Kinesis, SageMaker, Bedrock, and Step Functions.",
#     version="2.0.0"
# )

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # Attach AWS Integrated Routing Modules
# app.include_router(users.router)
# app.include_router(coordination.router)
# app.include_router(analytics.router)

# @app.get("/health")
# def verify_cloud_mesh_health():
#     return {
#         "status": "healthy",
#         "aws_region_mesh": "ap-south-1",
#         "services": {
#             "aurora_postgresql": "connected",
#             "kinesis_telemetry": "active",
#             "dynamodb_sessions": "ready",
#             "sagemaker_inference": "operational",
#             "bedrock_llm": "provisioned"
#         }
#     }

# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base

# Import all completed control routers
from app.routers.users import router as users_router
from app.routers.analytics import router as analytics_router
from app.routers.coordination import router as coordination_router

# Bind database tables down on launch
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Blood Warriors Control Engine", version="1.0.0")

# ENFORCE CORS MIDDLEWARE GUARDRAILS: This prevents browser blockings!
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows browser connection windows
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount endpoints into routing tables
app.include_router(users_router)
app.include_router(analytics_router)
app.include_router(coordination_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)