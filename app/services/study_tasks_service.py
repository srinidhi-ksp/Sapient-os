"""
Sapient OS — Study Tasks Service
Business logic for all study task operations.

Two-level ownership verification on every operation:
  Level 1: Verify the study_goal belongs to the authenticated user
           This uses study_goals_repository.get_study_goal_by_id()
           which already filters by both goal_id AND user_id

  Level 2: Verify the task belongs to that study_goal
           This uses study_tasks_repository functions
           which filter by both task_id AND goal_id

Business Rules:
  1. Goal must exist and belong to the user before any task operation
  2. Task must belong to the goal before update/delete/complete
  3. completed_hours must not exceed estimated_hours
  4. Getting all tasks for a non-existent goal returns 404
  5. Empty task list returns 200 with empty array (not 404)
  6. Marking a task complete auto-sets completed_hours
     to estimated_hours if not already set
"""

import logging
from typing import List
from app.repositories.study_tasks_repository import (
    create_task,
    get_all_tasks_for_goal,
    get_task_by_id,
    update_task,
    delete_task,
    mark_task_complete,
    get_task_counts_for_goal
)
from app.repositories.study_goals_repository import (
    get_study_goal_by_id
)
from app.utils.exceptions import not_found, bad_request, internal_error

logger = logging.getLogger(__name__)


def _verify_goal_ownership(goal_id: str, user_id: str) -> dict:
    goal = get_study_goal_by_id(goal_id, user_id)
    if goal is None:
        raise not_found(
            "Study goal not found or you do not have permission to access it."
        )
    return goal


def create_new_task(
    goal_id: str,
    user_id: str,
    task_data: dict
) -> dict:
    try:
        # Level 1: Verify goal ownership
        goal = _verify_goal_ownership(goal_id, user_id)

        # Business rule: task deadline should not be
        # after the exam date of the parent goal
        task_deadline = task_data.get("deadline")
        goal_exam_date = goal.get("exam_date")

        if task_deadline and goal_exam_date:
            # Convert to strings for comparison if needed
            deadline_str = str(task_deadline)
            exam_str = str(goal_exam_date)

            if deadline_str > exam_str:
                raise bad_request(
                    f"Task deadline ({task_deadline}) cannot be after "
                    f"the exam date ({goal_exam_date})."
                )

        # Remove None values
        clean_data = {
            key: value
            for key, value in task_data.items()
            if value is not None
        }

        # Convert date to string for Supabase
        if "deadline" in clean_data:
            clean_data["deadline"] = str(clean_data["deadline"])

        new_task = create_task(goal_id, clean_data)

        logger.info(f"Task created under goal {goal_id} for user {user_id}")
        return new_task

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error creating task: {str(e)}")
        raise internal_error("Failed to create study task.")


def get_all_tasks(goal_id: str, user_id: str) -> dict:
    try:
        # Level 1: Verify goal ownership
        _verify_goal_ownership(goal_id, user_id)

        # Fetch all tasks and counts
        tasks = get_all_tasks_for_goal(goal_id)
        counts = get_task_counts_for_goal(goal_id)

        return {
            "goal_id": goal_id,
            "total": counts["total"],
            "completed": counts["completed"],
            "in_progress": counts["in_progress"],
            "pending": counts["pending"],
            "tasks": tasks
        }

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error fetching tasks for goal {goal_id}: {str(e)}")
        raise internal_error("Failed to retrieve study tasks.")


def get_single_task(
    task_id: str,
    goal_id: str,
    user_id: str
) -> dict:
    try:
        # Level 1: Verify goal ownership
        _verify_goal_ownership(goal_id, user_id)

        # Level 2: Verify task belongs to this goal
        task = get_task_by_id(task_id, goal_id)

        if task is None:
            raise not_found(
                "Task not found or does not belong to this study goal."
            )

        return task

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error fetching task {task_id}: {str(e)}")
        raise internal_error("Failed to retrieve study task.")


def update_existing_task(
    task_id: str,
    goal_id: str,
    user_id: str,
    update_data: dict
) -> dict:
    try:
        # Level 1: Verify goal ownership
        _verify_goal_ownership(goal_id, user_id)

        # Level 2: Verify task exists and belongs to goal
        existing_task = get_task_by_id(task_id, goal_id)
        if existing_task is None:
            raise not_found(
                "Task not found or does not belong to this study goal."
            )

        # Business rule: completed_hours must not exceed estimated_hours
        completed_hours = update_data.get("completed_hours")
        estimated_hours = (
            update_data.get("estimated_hours")
            or existing_task.get("estimated_hours")
        )

        if (
            completed_hours is not None
            and estimated_hours is not None
            and completed_hours > estimated_hours
        ):
            raise bad_request(
                f"completed_hours ({completed_hours}) cannot exceed "
                f"estimated_hours ({estimated_hours})."
            )

        # Strip None values — PATCH behaviour
        clean_update = {
            key: value
            for key, value in update_data.items()
            if value is not None
        }

        if not clean_update:
            logger.info(f"No fields to update for task {task_id}")
            return existing_task

        # Convert date to string
        if "deadline" in clean_update:
            clean_update["deadline"] = str(clean_update["deadline"])

        # Auto-update status based on completed_hours if not explicitly set
        if (
            "completed_hours" in clean_update
            and "status" not in clean_update
        ):
            new_completed = clean_update["completed_hours"]
            est = estimated_hours or 0
            if new_completed == 0:
                clean_update["status"] = "Pending"
            elif est > 0 and new_completed >= est:
                clean_update["status"] = "Completed"
            else:
                clean_update["status"] = "In Progress"

        updated_task = update_task(task_id, goal_id, clean_update)

        if updated_task is None:
            raise not_found("Task not found after update.")

        logger.info(f"Task {task_id} updated")
        return updated_task

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error updating task {task_id}: {str(e)}")
        raise internal_error("Failed to update study task.")


def delete_existing_task(
    task_id: str,
    goal_id: str,
    user_id: str
) -> dict:
    try:
        # Level 1: Verify goal ownership
        _verify_goal_ownership(goal_id, user_id)

        # Level 2: Verify task belongs to this goal
        existing_task = get_task_by_id(task_id, goal_id)
        if existing_task is None:
            raise not_found(
                "Task not found or does not belong to this study goal."
            )

        success = delete_task(task_id, goal_id)

        if not success:
            raise not_found("Task could not be deleted.")

        logger.info(f"Task {task_id} deleted from goal {goal_id}")
        return {
            "message": "Study task deleted successfully",
            "id": task_id
        }

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error deleting task {task_id}: {str(e)}")
        raise internal_error("Failed to delete study task.")


def complete_task(
    task_id: str,
    goal_id: str,
    user_id: str
) -> dict:
    try:
        # Level 1: Verify goal ownership
        _verify_goal_ownership(goal_id, user_id)

        # Level 2: Verify task belongs to this goal
        existing_task = get_task_by_id(task_id, goal_id)
        if existing_task is None:
            raise not_found(
                "Task not found or does not belong to this study goal."
            )

        # Check if already completed
        if existing_task.get("status") == "Completed":
            logger.info(f"Task {task_id} already completed — returning as is")
            return existing_task

        completed_task = mark_task_complete(task_id, goal_id)

        if completed_task is None:
            raise not_found("Task not found after completion attempt.")

        logger.info(f"Task {task_id} marked as completed")
        return completed_task

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error completing task {task_id}: {str(e)}")
        raise internal_error("Failed to mark task as complete.")