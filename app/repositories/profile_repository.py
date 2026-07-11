"""
Sapient OS — Profile Repository
Direct database operations for the profiles table.

Responsibilities:
  - Insert profile row
  - Fetch profile row
  - Update profile row
  - Check if profile exists

This layer only talks to the database.
It does NOT make business decisions.
It does NOT raise HTTP exceptions.
It returns raw data or None.

All callers must handle None return values.
"""

import logging
from typing import Optional
from app.database.supabase import supabase

logger = logging.getLogger(__name__)


def get_profile_by_user_id(user_id: str) -> Optional[dict]:
    try:
        response = (
            supabase
            .table("profiles")
            .select("*")
            .eq("user_id", user_id)
            .single()
            .execute()
        )
        return response.data

    except Exception as e:
        error_message = str(e).lower()

        # Supabase returns PGRST116 when no row is found with .single()
        # This is not an error for us — it just means no profile exists
        if "pgrst116" in error_message or "no rows" in error_message:
            logger.info(f"No profile found for user_id: {user_id}")
            return None

        logger.error(f"Database error fetching profile for {user_id}: {str(e)}")
        raise


def create_profile(user_id: str, email: str, profile_data: dict) -> dict:
    try:
        data_to_insert = {
            "user_id": user_id,
            "email": email,
            **profile_data
        }

        response = (
            supabase
            .table("profiles")
            .insert(data_to_insert)
            .execute()
        )

        if not response.data:
            raise Exception("Insert returned no data")

        logger.info(f"Profile created for user_id: {user_id}")
        return response.data[0]

    except Exception as e:
        logger.error(f"Database error creating profile for {user_id}: {str(e)}")
        raise


def update_profile(user_id: str, update_data: dict) -> Optional[dict]:
    try:
        response = (
            supabase
            .table("profiles")
            .update(update_data)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            logger.warning(f"Update returned no data for user_id: {user_id}")
            return None

        logger.info(f"Profile updated for user_id: {user_id}")
        return response.data[0]

    except Exception as e:
        logger.error(f"Database error updating profile for {user_id}: {str(e)}")
        raise


def profile_exists(user_id: str) -> bool:
    try:
        response = (
            supabase
            .table("profiles")
            .select("id")
            .eq("user_id", user_id)
            .execute()
        )
        return len(response.data) > 0

    except Exception as e:
        logger.error(f"Database error checking profile existence for {user_id}: {str(e)}")
        return False