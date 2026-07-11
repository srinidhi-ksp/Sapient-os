"""
Sapient OS — Profile Controller
Bridge between API layer and Profile Service.

Responsibilities:
  - Receive validated request data from the API
  - Convert Pydantic schemas to plain dicts for the service
  - Call the appropriate service function
  - Wrap the service result in the correct response schema

This layer does NOT:
  - Contain business logic
  - Access the database directly
  - Validate input data (Pydantic handles that)
"""

import logging
from app.services.profile_service import (
    get_my_profile,
    create_my_profile,
    update_my_profile
)
from app.schemas.profile_schema import (
    CreateProfileRequest,
    UpdateProfileRequest,
    ProfileResponse,
    ProfileCreatedResponse,
    ProfileUpdatedResponse
)

logger = logging.getLogger(__name__)


def handle_get_profile(user_id: str) -> ProfileResponse:
    logger.info(f"Get profile request for user: {user_id}")
    profile = get_my_profile(user_id)
    return ProfileResponse(**profile)


def handle_create_profile(
    user_id: str,
    email: str,
    request: CreateProfileRequest
) -> ProfileCreatedResponse:
    logger.info(f"Create profile request for user: {user_id}")

    # Convert Pydantic model to dict for the service layer
    profile_data = request.model_dump()

    new_profile = create_my_profile(user_id, email, profile_data)

    return ProfileCreatedResponse(
        message="Profile created successfully",
        profile=ProfileResponse(**new_profile)
    )


def handle_update_profile(
    user_id: str,
    request: UpdateProfileRequest
) -> ProfileUpdatedResponse:

    logger.info(f"Update profile request for user: {user_id}")

    # Convert to dict — None values indicate fields not provided
    update_data = request.model_dump()

    updated_profile = update_my_profile(user_id, update_data)

    return ProfileUpdatedResponse(
        message="Profile updated successfully",
        profile=ProfileResponse(**updated_profile)
    )