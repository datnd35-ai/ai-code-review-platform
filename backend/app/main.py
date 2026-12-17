from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging

configure_logging(settings.log_level)

app = FastAPI(title=settings.project_name, version="0.1.0")
app.add_middleware(
	CORSMiddleware,
	allow_origins=[
		"http://localhost:4200",
		"http://127.0.0.1:4200",
		"http://localhost:4201",
		"http://127.0.0.1:4201",
	],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)
app.include_router(api_router, prefix="/api/v1")
