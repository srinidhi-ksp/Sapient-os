"""
Sapient OS — Profile API Routes
Defines all /profile/* endpoints.

Routes:
  GET  /profile/me   — Get current user's profile (protected)
  POST /profile/     — Create profile (protected)
  PUT  /profile/     — Update profile (protected)

All routes are protected.
A valid JWT token is required for every request.
The prefix "/profile" is applied in main.py.
"""

import logging
from fastapi import APIRouter, Depends, status

from app.schemas.profile_schema import (
    CreateProfileRequest,
    UpdateProfileRequest,
    ProfileResponse,
    ProfileCreatedResponse,
    ProfileUpdatedResponse
)
from app.controllers.profile_controller import (
    handle_get_profile,
    handle_create_profile,
    handle_update_profile
)
from app.dependencies.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/me",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Get my profile",
    description=(
        "Returns the profile of the currently authenticated user. "
        "Returns 404 if no profile exists yet — "
        "use this to detect first-time login and redirect to profile setup."
    )
)
def get_my_profile(current_user: dict = Depends(get_current_user)):
    logger.info(f"GET /profile/me called by: {current_user['user_id']}")
    return handle_get_profile(current_user["user_id"])


@router.post(
    "/",
    response_model=ProfileCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create my profile",
    description=(
        "Creates the student profile for the first time. "
        "Only full_name is required. All other fields are optional. "
        "Returns 409 if a profile already exists — use PUT to update."
    )
)
def create_profile(
    request: CreateProfileRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(f"POST /profile/ called by: {current_user['user_id']}")
    return handle_create_profile(
        user_id=current_user["user_id"],
        email=current_user["email"],
        request=request
    )


@router.put(
    "/",
    response_model=ProfileUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Update my profile",
    description=(
        "Updates the existing student profile. "
        "Only fields provided in the request body are updated. "
        "Fields not included remain unchanged. "
        "Returns 404 if profile does not exist yet — use POST first."
    )
)
def update_profile(
    request: UpdateProfileRequest,
    current_user: dict = Depends(get_current_user)
):

    logger.info(f"PUT /profile/ called by: {current_user['user_id']}")
    return handle_update_profile(
        user_id=current_user["user_id"],
        request=request
    )