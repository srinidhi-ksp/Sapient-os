"""
Sapient OS — Projects Service
Business logic for all project operations.

Business Rules:
  1. A user can only access their own projects
  2. A project that does not exist returns 404
  3. Deleting a project cascades to all project_tasks (DB handles this)
  4. Progress update auto-adjusts status
     (On Hold is never auto-set — only manual)
  5. None values stripped before DB updates (PATCH behaviour)
  6. deadline is optional — no past-date restriction is enforced here
     because Pydantic already handles it at schema level
  7. GET all returns empty list when none — never 404
"""

import logging
from typing import List
from app.repositories.projects_repository import (
    create_project,
    get_all_projects,
    get_project_by_id,
    update_project,
    delete_project,
    update_project_progress,
    get_project_status_counts
)
from app.utils.exceptions import not_found, internal_error

logger = logging.getLogger(__name__)


def create_new_project(user_id: str, project_data: dict) -> dict:
    """
    Creates a new project for the authenticated user.

    Called by: POST /projects/
    """
    try:
        clean_data = {
            key: value
            for key, value in project_data.items()
            if value is not None
        }

        if "deadline" in clean_data:
            clean_data["deadline"] = str(clean_data["deadline"])

        new_project = create_project(user_id, clean_data)

        logger.info(f"Project created for user: {user_id}")
        return new_project

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error creating project: {str(e)}")
        raise internal_error("Failed to create project.")


def get_all_projects_for_user(user_id: str) -> dict:
    """
    Retrieves all projects with status count summary.

    Called by: GET /projects/
    Returns empty list — never 404 for empty.
    """
    try:
        projects = get_all_projects(user_id)
        counts = get_project_status_counts(user_id)

        return {
            "total": len(projects),
            "planning_count": counts["planning_count"],
            "in_progress_count": counts["in_progress_count"],
            "completed_count": counts["completed_count"],
            "on_hold_count": counts["on_hold_count"],
            "projects": projects
        }

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error fetching projects for user {user_id}: {str(e)}")
        raise internal_error("Failed to retrieve projects.")


def get_single_project(project_id: str, user_id: str) -> dict:
    """
    Retrieves a single project by ID.
    Enforces ownership.

    Called by: GET /projects/{id}
    """
    try:
        project = get_project_by_id(project_id, user_id)

        if project is None:
            raise not_found(
                "Project not found. "
                "It may not exist or you may not have permission to access it."
            )

        return project

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error fetching project {project_id}: {str(e)}")
        raise internal_error("Failed to retrieve project.")


def update_existing_project(
    project_id: str,
    user_id: str,
    update_data: dict
) -> dict:
    """
    Updates an existing project.
    Only updates fields that were provided (PATCH behaviour).
    Enforces ownership.

    Called by: PUT /projects/{id}
    """
    try:
        existing = get_project_by_id(project_id, user_id)
        if existing is None:
            raise not_found(
                "Project not found or you do not have "
                "permission to update it."
            )

        clean_update = {
            key: value
            for key, value in update_data.items()
            if value is not None
        }

        if not clean_update:
            logger.info(f"No fields to update for project {project_id}")
            return existing

        if "deadline" in clean_update:
            clean_update["deadline"] = str(clean_update["deadline"])

        updated_project = update_project(project_id, user_id, clean_update)

        if updated_project is None:
            raise not_found("Project not found after update attempt.")

        logger.info(f"Project {project_id} updated for user: {user_id}")
        return updated_project

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error updating project {project_id}: {str(e)}")
        raise internal_error("Failed to update project.")


def delete_existing_project(project_id: str, user_id: str) -> dict:
    """
    Deletes a project and all its project_tasks (via CASCADE).
    Enforces ownership before deletion.

    Called by: DELETE /projects/{id}
    """
    try:
        existing = get_project_by_id(project_id, user_id)
        if existing is None:
            raise not_found(
                "Project not found or you do not have "
                "permission to delete it."
            )

        success = delete_project(project_id, user_id)

        if not success:
            raise not_found("Project could not be deleted.")

        logger.info(f"Project {project_id} deleted for user: {user_id}")
        return {
            "message": "Project deleted successfully",
            "id": project_id
        }

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error deleting project {project_id}: {str(e)}")
        raise internal_error("Failed to delete project.")


def update_project_completion(
    project_id: str,
    user_id: str,
    completion_percentage: int
) -> dict:
    """
    Updates completion_percentage.
    Auto-updates status:
      0%      → Planning
      1-99%   → In Progress
      100%    → Completed
    On Hold is never auto-set.

    Called by: PATCH /projects/{id}/progress
    """
    try:
        existing = get_project_by_id(project_id, user_id)
        if existing is None:
            raise not_found(
                "Project not found or you do not have "
                "permission to update it."
            )

        updated_project = update_project_progress(
            project_id, user_id, completion_percentage
        )

        if updated_project is None:
            raise not_found("Project not found after progress update.")

        logger.info(
            f"Progress updated to {completion_percentage}% "
            f"for project {project_id}"
        )
        return updated_project

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(
            f"Error updating progress for project {project_id}: {str(e)}"
        )
        raise internal_error("Failed to update project progress.")