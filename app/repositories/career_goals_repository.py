"""
Sapient OS — Career Goals Repository
Direct database operations for the career_goals table.

Same pattern as study_goals_repository.py:
  - Always filter by user_id to prevent cross-user access
  - Return raw dict/list/None — never raise HTTP exceptions
  - All errors logged and re-raised for the service to handle
"""

import logging
from typing import Optional, List
from app.database.supabase import supabase

logger = logging.getLogger(__name__)


def create_career_goal(user_id: str, goal_data: dict) -> dict:
    """
    Inserts a new career goal row.

    Args:
        user_id   — from JWT token
        goal_data — validated fields from CreateCareerGoalRequest

    Returns:
        dict — the newly created career goal row
    """
    try:
        data_to_insert = {
            "user_id": user_id,
            **goal_data
        }

        response = (
            supabase
            .table("career_goals")
            .insert(data_to_insert)
            .execute()
        )

        if not response.data:
            raise Exception("Insert returned no data")

        logger.info(f"Career goal created for user: {user_id}")
        return response.data[0]

    except Exception as e:
        logger.error(f"DB error creating career goal for {user_id}: {str(e)}")
        raise


def get_all_career_goals(user_id: str) -> List[dict]:
    """
    Fetches all career goals for a user.
    Ordered by created_at descending so most recently
    added goals appear first (career goals don't have
    a natural "nearest deadline" sort like study goals,
    since target_date is optional).

    Args:
        user_id — filters results to only this user's goals

    Returns:
        List of dicts — empty list if no goals exist
    """
    try:
        response = (
            supabase
            .table("career_goals")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )

        logger.info(
            f"Fetched {len(response.data)} career goals for user: {user_id}"
        )
        return response.data or []

    except Exception as e:
        logger.error(f"DB error fetching career goals for {user_id}: {str(e)}")
        raise


def get_career_goal_by_id(goal_id: str, user_id: str) -> Optional[dict]:
    """
    Fetches a single career goal by its ID.
    Always filters by BOTH goal_id AND user_id.

    Args:
        goal_id — the UUID of the career goal
        user_id — the authenticated user's ID

    Returns:
        dict — the career goal if found and belongs to user
        None — if not found or belongs to a different user
    """
    try:
        response = (
            supabase
            .table("career_goals")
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
                f"Career goal {goal_id} not found for user: {user_id}"
            )
            return None

        logger.error(f"DB error fetching career goal {goal_id}: {str(e)}")
        raise


def update_career_goal(
    goal_id: str,
    user_id: str,
    update_data: dict
) -> Optional[dict]:
    """
    Updates fields of an existing career goal.
    Always filters by BOTH goal_id AND user_id.

    Returns:
        dict — the updated career goal
        None — if not found or belongs to different user
    """
    try:
        response = (
            supabase
            .table("career_goals")
            .update(update_data)
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            logger.warning(f"Update returned no data for goal {goal_id}")
            return None

        logger.info(f"Career goal {goal_id} updated for user: {user_id}")
        return response.data[0]

    except Exception as e:
        logger.error(f"DB error updating career goal {goal_id}: {str(e)}")
        raise


def delete_career_goal(goal_id: str, user_id: str) -> bool:
    """
    Deletes a career goal row.
    Always filters by BOTH goal_id AND user_id.

    Returns:
        True  — deletion successful
        False — not found or wrong user
    """
    try:
        response = (
            supabase
            .table("career_goals")
            .delete()
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            logger.warning(f"Delete returned no data for goal {goal_id}")
            return False

        logger.info(f"Career goal {goal_id} deleted for user: {user_id}")
        return True

    except Exception as e:
        logger.error(f"DB error deleting career goal {goal_id}: {str(e)}")
        raise


def update_career_progress(
    goal_id: str,
    user_id: str,
    progress: int
) -> Optional[dict]:
    """
    Updates only the progress field of a career goal.
    Also auto-updates status based on progress:
      0%      → Not Started
      1-99%   → In Progress
      100%    → Achieved

    Returns:
        dict — updated career goal
        None — if not found
    """
    try:
        if progress == 0:
            new_status = "Not Started"
        elif progress == 100:
            new_status = "Achieved"
        else:
            new_status = "In Progress"

        response = (
            supabase
            .table("career_goals")
            .update({
                "progress": progress,
                "status": new_status
            })
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            return None

        logger.info(f"Progress updated to {progress}% for goal {goal_id}")
        return response.data[0]

    except Exception as e:
        logger.error(
            f"DB error updating progress for goal {goal_id}: {str(e)}"
        )
        raise