"""
Sapient OS — Career Goals Service
Business logic for all career goal operations.

Business Rules:
  1. A user can only access their own career goals
  2. A goal that does not exist returns 404
  3. Progress update auto-adjusts status
  4. None values stripped before database updates (PATCH behaviour)
  5. target_date validation happens at schema level (Pydantic)
"""

import logging
from typing import List
from app.repositories.career_goals_repository import (
    create_career_goal,
    get_all_career_goals,
    get_career_goal_by_id,
    update_career_goal,
    delete_career_goal,
    update_career_progress
)
from app.utils.exceptions import not_found, internal_error

logger = logging.getLogger(__name__)


def create_new_career_goal(user_id: str, goal_data: dict) -> dict:
    """
    Creates a new career goal for the authenticated user.

    Called by: POST /career-goals/
    """
    try:
        clean_data = {
            key: value
            for key, value in goal_data.items()
            if value is not None
        }

        if "target_date" in clean_data:
            clean_data["target_date"] = str(clean_data["target_date"])

        new_goal = create_career_goal(user_id, clean_data)

        logger.info(f"Career goal created for user: {user_id}")
        return new_goal

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error creating career goal: {str(e)}")
        raise internal_error("Failed to create career goal.")


def get_all_goals_for_user(user_id: str) -> List[dict]:
    """
    Retrieves all career goals for the authenticated user.

    Called by: GET /career-goals/
    Returns empty list if none exist — never 404 for an empty list.
    """
    try:
        goals = get_all_career_goals(user_id)
        logger.info(f"Retrieved {len(goals)} career goals for user: {user_id}")
        return goals

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error fetching career goals: {str(e)}")
        raise internal_error("Failed to retrieve career goals.")


def get_single_goal(goal_id: str, user_id: str) -> dict:
    """
    Retrieves a single career goal by ID.
    Enforces ownership.

    Called by: GET /career-goals/{id}
    """
    try:
        goal = get_career_goal_by_id(goal_id, user_id)

        if goal is None:
            raise not_found(
                "Career goal not found. "
                "It may not exist or you may not have permission to access it."
            )

        return goal

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error fetching career goal {goal_id}: {str(e)}")
        raise internal_error("Failed to retrieve career goal.")


def update_existing_goal(
    goal_id: str,
    user_id: str,
    update_data: dict
) -> dict:
    """
    Updates an existing career goal.
    Only updates fields that were provided (PATCH behaviour).
    Enforces ownership.

    Called by: PUT /career-goals/{id}
    """
    try:
        existing = get_career_goal_by_id(goal_id, user_id)
        if existing is None:
            raise not_found(
                "Career goal not found or you do not have permission to update it."
            )

        clean_update = {
            key: value
            for key, value in update_data.items()
            if value is not None
        }

        if not clean_update:
            logger.info(f"No fields to update for goal {goal_id}")
            return existing

        if "target_date" in clean_update:
            clean_update["target_date"] = str(clean_update["target_date"])

        updated_goal = update_career_goal(goal_id, user_id, clean_update)

        if updated_goal is None:
            raise not_found("Career goal not found after update attempt.")

        logger.info(f"Career goal {goal_id} updated for user: {user_id}")
        return updated_goal

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error updating career goal {goal_id}: {str(e)}")
        raise internal_error("Failed to update career goal.")


def delete_existing_goal(goal_id: str, user_id: str) -> dict:
    """
    Deletes a career goal.
    Enforces ownership before deletion.

    Called by: DELETE /career-goals/{id}
    """
    try:
        existing = get_career_goal_by_id(goal_id, user_id)
        if existing is None:
            raise not_found(
                "Career goal not found or you do not have permission to delete it."
            )

        success = delete_career_goal(goal_id, user_id)

        if not success:
            raise not_found("Career goal could not be deleted.")

        logger.info(f"Career goal {goal_id} deleted for user: {user_id}")
        return {
            "message": "Career goal deleted successfully",
            "id": goal_id
        }

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error deleting career goal {goal_id}: {str(e)}")
        raise internal_error("Failed to delete career goal.")


def update_goal_progress(
    goal_id: str,
    user_id: str,
    progress: int
) -> dict:
    """
    Updates progress percentage of a career goal.
    Auto-updates status:
      0%      → Not Started
      1-99%   → In Progress
      100%    → Achieved

    Called by: PATCH /career-goals/{id}/progress
    """
    try:
        existing = get_career_goal_by_id(goal_id, user_id)
        if existing is None:
            raise not_found(
                "Career goal not found or you do not have permission to update it."
            )

        updated_goal = update_career_progress(goal_id, user_id, progress)

        if updated_goal is None:
            raise not_found("Career goal not found after progress update.")

        logger.info(f"Progress updated to {progress}% for goal {goal_id}")
        return updated_goal

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error updating progress for goal {goal_id}: {str(e)}")
        raise internal_error("Failed to update career goal progress.")