"""
Sapient OS — Project Tasks Service
Business logic for all project task operations.

Two-level ownership verification on every operation:
  Level 1: Verify the project belongs to the authenticated user
           Uses projects_repository.get_project_by_id()
           which already filters by both project_id AND user_id

  Level 2: Verify the task belongs to that project
           Uses project_tasks_repository functions
           which filter by both task_id AND project_id

Business Rules:
  1. Project must exist and belong to the user
     before any task operation
  2. Task must belong to the project
     before update/delete/complete
  3. Task deadline must not be after parent project deadline
     (if project has a deadline set)
  4. Getting all tasks for a non-existent project returns 404
  5. Empty task list returns 200 with empty array, not 404
  6. Marking complete is idempotent — safe to call multiple times
"""

import logging
from typing import List
from app.repositories.project_tasks_repository import (
    create_project_task,
    get_all_project_tasks,
    get_project_task_by_id,
    update_project_task,
    delete_project_task,
    mark_project_task_complete,
    get_project_task_counts
)
from app.repositories.projects_repository import (
    get_project_by_id
)
from app.utils.exceptions import not_found, bad_request, internal_error

logger = logging.getLogger(__name__)


def _verify_project_ownership(project_id: str, user_id: str) -> dict:
    """
    Internal helper used by every service function.
    Verifies the project exists AND belongs to the user.

    Returns:
        dict — the project data if valid

    Raises:
        404 — if project not found or belongs to different user
    """
    project = get_project_by_id(project_id, user_id)
    if project is None:
        raise not_found(
            "Project not found or you do not have "
            "permission to access it."
        )
    return project


def create_new_project_task(
    project_id: str,
    user_id: str,
    task_data: dict
) -> dict:
    """
    Creates a new task under a project.

    Called by: POST /projects/{project_id}/tasks/

    Business Rule:
      Task deadline must not be after the project deadline.
      If the project has no deadline, no restriction applied.

    Args:
        project_id — from URL path
        user_id    — from JWT token
        task_data  — validated dict from CreateProjectTaskRequest

    Returns:
        dict — the newly created task

    Raises:
        404 — if project not found or not owned by user
        400 — if task deadline is after project deadline
        500 — if database error
    """
    try:
        # Level 1: Verify project ownership
        project = _verify_project_ownership(project_id, user_id)

        # Business rule: task deadline must not exceed project deadline
        task_deadline = task_data.get("deadline")
        project_deadline = project.get("deadline")

        if task_deadline and project_deadline:
            deadline_str = str(task_deadline)
            project_deadline_str = str(project_deadline)

            if deadline_str > project_deadline_str:
                raise bad_request(
                    f"Task deadline ({task_deadline}) cannot be after "
                    f"the project deadline ({project_deadline})."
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

        new_task = create_project_task(project_id, clean_data)

        logger.info(
            f"Project task created under project {project_id} "
            f"for user {user_id}"
        )
        return new_task

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error creating project task: {str(e)}")
        raise internal_error("Failed to create project task.")


def get_all_tasks_for_project(project_id: str, user_id: str) -> dict:
    try:
        # Level 1: Verify project ownership
        _verify_project_ownership(project_id, user_id)

        tasks = get_all_project_tasks(project_id)
        counts = get_project_task_counts(project_id)

        return {
            "project_id": project_id,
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
        # TEMPORARY: print full error for debugging
        import traceback
        print("=== FULL ERROR IN get_all_tasks_for_project ===")
        print(traceback.format_exc())
        print("=== END ERROR ===")
        logger.error(
            f"Error fetching tasks for project {project_id}: {str(e)}"
        )
        raise internal_error("Failed to retrieve project tasks.")

def get_single_project_task(
    task_id: str,
    project_id: str,
    user_id: str
) -> dict:
    """
    Retrieves a single project task by ID.

    Called by: GET /projects/{project_id}/tasks/{task_id}

    Raises:
        404 — if project or task not found
    """
    try:
        # Level 1: Verify project ownership
        _verify_project_ownership(project_id, user_id)

        # Level 2: Verify task belongs to this project
        task = get_project_task_by_id(task_id, project_id)

        if task is None:
            raise not_found(
                "Task not found or does not belong to this project."
            )

        return task

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error fetching project task {task_id}: {str(e)}")
        raise internal_error("Failed to retrieve project task.")


def update_existing_project_task(
    task_id: str,
    project_id: str,
    user_id: str,
    update_data: dict
) -> dict:
    """
    Updates an existing project task.
    Only updates provided fields (PATCH behaviour).

    Called by: PUT /projects/{project_id}/tasks/{task_id}

    Raises:
        404 — if project or task not found
        400 — if new deadline exceeds project deadline
    """
    try:
        # Level 1: Verify project ownership
        project = _verify_project_ownership(project_id, user_id)

        # Level 2: Verify task belongs to this project
        existing_task = get_project_task_by_id(task_id, project_id)
        if existing_task is None:
            raise not_found(
                "Task not found or does not belong to this project."
            )

        # Business rule: validate deadline against project deadline
        new_deadline = update_data.get("deadline")
        project_deadline = project.get("deadline")

        if new_deadline and project_deadline:
            if str(new_deadline) > str(project_deadline):
                raise bad_request(
                    f"Task deadline ({new_deadline}) cannot be after "
                    f"the project deadline ({project_deadline})."
                )

        # Strip None values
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

        updated_task = update_project_task(task_id, project_id, clean_update)

        if updated_task is None:
            raise not_found("Task not found after update.")

        logger.info(f"Project task {task_id} updated")
        return updated_task

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error updating project task {task_id}: {str(e)}")
        raise internal_error("Failed to update project task.")


def delete_existing_project_task(
    task_id: str,
    project_id: str,
    user_id: str
) -> dict:
    """
    Deletes a project task.

    Called by: DELETE /projects/{project_id}/tasks/{task_id}

    Raises:
        404 — if project or task not found
    """
    try:
        # Level 1: Verify project ownership
        _verify_project_ownership(project_id, user_id)

        # Level 2: Verify task belongs to this project
        existing_task = get_project_task_by_id(task_id, project_id)
        if existing_task is None:
            raise not_found(
                "Task not found or does not belong to this project."
            )

        success = delete_project_task(task_id, project_id)

        if not success:
            raise not_found("Task could not be deleted.")

        logger.info(
            f"Project task {task_id} deleted from project {project_id}"
        )
        return {
            "message": "Project task deleted successfully",
            "id": task_id
        }

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error deleting project task {task_id}: {str(e)}")
        raise internal_error("Failed to delete project task.")


def complete_project_task(
    task_id: str,
    project_id: str,
    user_id: str
) -> dict:
    """
    Marks a project task as Completed.
    Idempotent — safe to call on an already completed task.

    Called by: PATCH /projects/{project_id}/tasks/{task_id}/complete

    Raises:
        404 — if project or task not found
    """
    try:
        # Level 1: Verify project ownership
        _verify_project_ownership(project_id, user_id)

        # Level 2: Verify task belongs to this project
        existing_task = get_project_task_by_id(task_id, project_id)
        if existing_task is None:
            raise not_found(
                "Task not found or does not belong to this project."
            )

        # Idempotent: if already completed, return as-is
        if existing_task.get("status") == "Completed":
            logger.info(
                f"Project task {task_id} already completed — "
                "returning unchanged"
            )
            return existing_task

        completed_task = mark_project_task_complete(task_id, project_id)

        if completed_task is None:
            raise not_found("Task not found after completion attempt.")

        logger.info(f"Project task {task_id} marked as completed")
        return completed_task

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(
            f"Error completing project task {task_id}: {str(e)}"
        )
        raise internal_error("Failed to mark project task as complete.")