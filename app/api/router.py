"""Top-level versioned API router."""

from fastapi import APIRouter

from app.api.routes.drives import router as drives_router
from app.api.routes.registrations import router as registrations_router

api_router = APIRouter()
api_router.include_router(drives_router)
api_router.include_router(registrations_router)
