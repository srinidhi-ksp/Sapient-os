"""
Sapient OS — Study Goals Repository
Direct database operations for the study_goals table.

Responsibilities:
  - Insert study goal rows
  - Fetch study goal rows (one or many)
  - Update study goal rows
  - Delete study goal rows

Rules this layer follows:
  - Always filter by user_id to prevent cross-user data access
  - Returns raw dict data or None or list
  - Never raises HTTP exceptions
  - Never contains business logic
  - All errors are logged and re-raised for the service to handle
"""

import logging
from typing import Optional, List
from app.database.supabase import supabase

logger = logging.getLogger(__name__)


def create_study_goal(user_id: str, goal_data: dict) -> dict:
    try:
        data_to_insert = {
            "user_id": user_id,
            **goal_data
        }

        response = (
            supabase
            .table("study_goals")
            .insert(data_to_insert)
            .execute()
        )

        if not response.data:
            raise Exception("Insert returned no data")

        logger.info(f"Study goal created for user: {user_id}")
        return response.data[0]

    except Exception as e:
        logger.error(f"DB error creating study goal for {user_id}: {str(e)}")
        raise


def get_all_study_goals(user_id: str) -> List[dict]:
    try:
        response = (
            supabase
            .table("study_goals")
            .select("*")
            .eq("user_id", user_id)
            .order("exam_date", desc=False)
            .execute()
        )

        logger.info(
            f"Fetched {len(response.data)} study goals for user: {user_id}"
        )
        return response.data or []

    except Exception as e:
        logger.error(f"DB error fetching study goals for {user_id}: {str(e)}")
        raise


def get_study_goal_by_id(goal_id: str, user_id: str) -> Optional[dict]:
    try:
        response = (
            supabase
            .table("study_goals")
            .select("*")
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .single()
            .execute()
        )

        return response.data

    except Exception as e:
        error_message = str(e).lower()

        if "pgrst116" in error_message or "no rows" in error_message:
            logger.info(
                f"Study goal {goal_id} not found for user: {user_id}"
            )
            return None

        logger.error(f"DB error fetching study goal {goal_id}: {str(e)}")
        raise


def update_study_goal(
    goal_id: str,
    user_id: str,
    update_data: dict
) -> Optional[dict]:
    try:
        response = (
            supabase
            .table("study_goals")
            .update(update_data)
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            logger.warning(
                f"Update returned no data for goal {goal_id}"
            )
            return None

        logger.info(f"Study goal {goal_id} updated for user: {user_id}")
        return response.data[0]

    except Exception as e:
        logger.error(f"DB error updating study goal {goal_id}: {str(e)}")
        raise


def delete_study_goal(goal_id: str, user_id: str) -> bool:
    try:
        response = (
            supabase
            .table("study_goals")
            .delete()
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            logger.warning(
                f"Delete returned no data for goal {goal_id} "
                f"— may not exist or wrong user"
            )
            return False

        logger.info(f"Study goal {goal_id} deleted for user: {user_id}")
        return True

    except Exception as e:
        logger.error(f"DB error deleting study goal {goal_id}: {str(e)}")
        raise


def update_progress(
    goal_id: str,
    user_id: str,
    completion_percentage: int
) -> Optional[dict]:
    try:
        # Determine status based on progress
        if completion_percentage == 0:
            new_status = "Pending"
        elif completion_percentage == 100:
            new_status = "Completed"
        else:
            new_status = "In Progress"

        response = (
            supabase
            .table("study_goals")
            .update({
                "completion_percentage": completion_percentage,
                "status": new_status
            })
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            return None

        logger.info(
            f"Progress updated to {completion_percentage}% "
            f"for goal {goal_id}"
        )
        return response.data[0]

    except Exception as e:
        logger.error(
            f"DB error updating progress for goal {goal_id}: {str(e)}"
        )
        raise