"""
Sapient OS — Profile Service
Business logic for all profile operations.

Responsibilities:
  - Enforce business rules
    (e.g. cannot create two profiles for the same user)
  - Call repository functions for database access
  - Transform raw database data into clean response dicts
  - Raise appropriate HTTP exceptions on failure

Business Rules:
  - One user can have exactly one profile (enforced here AND in DB)
  - email and user_id come from JWT, never from the request body
  - Only provided fields are updated (PATCH behaviour)
  - Profile must exist before it can be updated
"""

import logging
from typing import Optional
from app.repositories.profile_repository import (
    get_profile_by_user_id,
    create_profile,
    update_profile,
    profile_exists
)
from app.utils.exceptions import not_found, conflict, internal_error

logger = logging.getLogger(__name__)


def get_my_profile(user_id: str) -> dict:
    try:
        profile = get_profile_by_user_id(user_id)

        if profile is None:
            logger.info(f"Profile not found for user: {user_id}")
            raise not_found(
                "Profile not found. Please complete your profile setup."
            )

        logger.info(f"Profile retrieved for user: {user_id}")
        return profile

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error fetching profile for {user_id}: {str(e)}")
        raise internal_error("Failed to retrieve profile.")


def create_my_profile(user_id: str, email: str, profile_data: dict) -> dict:
    try:
        # Business rule: One user = One profile
        if profile_exists(user_id):
            logger.warning(f"Duplicate profile creation attempt for user: {user_id}")
            raise conflict(
                "Profile already exists. Use PUT /profile/ to update it."
            )

        # Remove None values — don't insert null for optional fields
        # that weren't provided. Let the database use its defaults.
        clean_data = {
            key: value
            for key, value in profile_data.items()
            if value is not None
        }

        new_profile = create_profile(user_id, email, clean_data)

        logger.info(f"Profile created for user: {user_id}")
        return new_profile

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error creating profile for {user_id}: {str(e)}")
        raise internal_error("Failed to create profile.")


def update_my_profile(user_id: str, update_data: dict) -> dict:
    try:
        # Business rule: Profile must exist to update it
        if not profile_exists(user_id):
            raise not_found(
                "Profile not found. Please create your profile first "
                "using POST /profile/"
            )

        # Only update fields that were actually provided
        # If a field is None, it means the client didn't send it
        # so we should not overwrite the existing value
        clean_update = {
            key: value
            for key, value in update_data.items()
            if value is not None
        }

        if not clean_update:
            # Client sent a request with all None values
            # Nothing to update — just return current profile
            logger.info(f"No fields to update for user: {user_id}")
            return get_profile_by_user_id(user_id)

        updated_profile = update_profile(user_id, clean_update)

        if updated_profile is None:
            raise not_found("Profile not found after update attempt.")

        logger.info(f"Profile updated for user: {user_id}")
        return updated_profile

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error updating profile for {user_id}: {str(e)}")
        raise internal_error("Failed to update profile.")