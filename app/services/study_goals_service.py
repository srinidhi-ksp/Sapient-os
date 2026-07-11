"""
Sapient OS — Study Goals Service
Business logic for all study goal operations.

Business Rules enforced here:
  1. A user can only access their own study goals
     (enforced by passing user_id to every repository call)
  2. A goal that does not exist returns 404
  3. Deleting a goal also deletes its tasks (handled by DB CASCADE)
  4. Progress update automatically adjusts status
  5. None values are stripped before database updates
     (PATCH behaviour — only update what was sent)
  6. Exam date validation happens at schema level
     (Pydantic catches past dates automatically)

This layer does NOT:
  - Know about HTTP requests/responses
  - Access the database directly
  - Format API responses (that is the controller's job)
"""

import logging
from typing import List
from app.repositories.study_goals_repository import (
    create_study_goal,
    get_all_study_goals,
    get_study_goal_by_id,
    update_study_goal,
    delete_study_goal,
    update_progress
)
from app.utils.exceptions import not_found, internal_error

logger = logging.getLogger(__name__)


def create_new_study_goal(user_id: str, goal_data: dict) -> dict:
    try:
        # Remove None values — let database use column defaults
        clean_data = {
            key: value
            for key, value in goal_data.items()
            if value is not None
        }

        # Convert date object to string for Supabase
        if "exam_date" in clean_data:
            clean_data["exam_date"] = str(clean_data["exam_date"])

        new_goal = create_study_goal(user_id, clean_data)

        logger.info(f"Study goal created for user: {user_id}")
        return new_goal

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error creating study goal: {str(e)}")
        raise internal_error("Failed to create study goal.")


def get_all_goals_for_user(user_id: str) -> List[dict]:
    try:
        goals = get_all_study_goals(user_id)
        logger.info(f"Retrieved {len(goals)} goals for user: {user_id}")
        return goals

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error fetching study goals: {str(e)}")
        raise internal_error("Failed to retrieve study goals.")


def get_single_goal(goal_id: str, user_id: str) -> dict:
    try:
        goal = get_study_goal_by_id(goal_id, user_id)

        if goal is None:
            raise not_found(
                f"Study goal not found. "
                f"It may not exist or you may not have permission to access it."
            )

        return goal

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error fetching goal {goal_id}: {str(e)}")
        raise internal_error("Failed to retrieve study goal.")


def update_existing_goal(
    goal_id: str,
    user_id: str,
    update_data: dict
) -> dict:
    try:
        # Verify the goal exists and belongs to this user
        existing = get_study_goal_by_id(goal_id, user_id)
        if existing is None:
            raise not_found(
                "Study goal not found or you do not have permission to update it."
            )

        # Strip None values — only update fields that were sent
        clean_update = {
            key: value
            for key, value in update_data.items()
            if value is not None
        }

        if not clean_update:
            # Nothing to update — return current state
            logger.info(f"No fields to update for goal {goal_id}")
            return existing

        # Convert date to string if present
        if "exam_date" in clean_update:
            clean_update["exam_date"] = str(clean_update["exam_date"])

        updated_goal = update_study_goal(goal_id, user_id, clean_update)

        if updated_goal is None:
            raise not_found("Study goal not found after update attempt.")

        logger.info(f"Study goal {goal_id} updated for user: {user_id}")
        return updated_goal

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error updating goal {goal_id}: {str(e)}")
        raise internal_error("Failed to update study goal.")


def delete_existing_goal(goal_id: str, user_id: str) -> dict:
    try:
        # Verify ownership before deleting
        existing = get_study_goal_by_id(goal_id, user_id)
        if existing is None:
            raise not_found(
                "Study goal not found or you do not have permission to delete it."
            )

        success = delete_study_goal(goal_id, user_id)

        if not success:
            raise not_found("Study goal could not be deleted.")

        logger.info(f"Study goal {goal_id} deleted for user: {user_id}")
        return {
            "message": "Study goal deleted successfully",
            "id": goal_id
        }

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error deleting goal {goal_id}: {str(e)}")
        raise internal_error("Failed to delete study goal.")


def update_goal_progress(
    goal_id: str,
    user_id: str,
    completion_percentage: int
) -> dict:
    try:
        # Verify ownership before updating
        existing = get_study_goal_by_id(goal_id, user_id)
        if existing is None:
            raise not_found(
                "Study goal not found or you do not have permission to update it."
            )

        updated_goal = update_progress(goal_id, user_id, completion_percentage)

        if updated_goal is None:
            raise not_found("Study goal not found after progress update.")

        logger.info(
            f"Progress updated to {completion_percentage}% "
            f"for goal {goal_id}"
        )
        return updated_goal

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error updating progress for goal {goal_id}: {str(e)}")
        raise internal_error("Failed to update study goal progress.")