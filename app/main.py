"""FastAPI application entry point."""

from fastapi import FastAPI

from app.api.ask import router as ask_router
from app.api.errors import register_error_handlers
from app.api.health import router as health_router
from app.config import get_settings


def create_app() -> FastAPI:
    """Build the FastAPI application."""
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        description="Team-scoped knowledge assistant. Authenticate with an API key.",
    )
    register_error_handlers(application)
    application.include_router(health_router)
    application.include_router(ask_router)
    return application


app = create_app()
