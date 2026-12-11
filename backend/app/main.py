from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging

configure_logging(settings.log_level)

app = FastAPI(title=settings.project_name, version="0.1.0")
app.include_router(api_router, prefix="/api/v1")
