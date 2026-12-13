from fastapi import APIRouter

from app.api.v1.endpoints.code_reviews import router as code_reviews_router
from app.api.v1.endpoints.github import router as github_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.models import router as models_router
from app.api.v1.endpoints.pull_requests import router as pull_requests_router
from app.api.v1.endpoints.repositories import router as repositories_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(github_router)
api_router.include_router(code_reviews_router)
api_router.include_router(repositories_router)
api_router.include_router(pull_requests_router)
api_router.include_router(models_router)
