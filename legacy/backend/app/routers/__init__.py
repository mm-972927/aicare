from app.routers.users import router as users_router
from app.routers.analytics import router as analytics_router
from app.routers.coordination import router as coordination_router

# List exposed routers for explicit importing inside main.py
__all__ = [
    "users_router",
    "analytics_router",
    "coordination_router"
]