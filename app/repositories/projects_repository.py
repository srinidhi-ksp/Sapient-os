"""
Sapient OS — Projects Repository
Direct database operations for the projects table.

Same ownership pattern as all prior modules:
  - Always filter by user_id
  - Return raw dict/list/None
  - Never raise HTTP exceptions
  - Log and re-raise for service to handle

Additional function:
  get_project_status_counts — for summary in ProjectsListResponse
  update_project_progress   — sets completion_percentage and auto-status
"""

import logging
from typing import Optional, List
from app.database.supabase import supabase

logger = logging.getLogger(__name__)


def create_project(user_id: str, project_data: dict) -> dict:
    """
    Inserts a new project row.

    Args:
        user_id      — from JWT token
        project_data — validated fields from CreateProjectRequest

    Returns:
        dict — the newly created project row
    """
    try:
        data_to_insert = {
            "user_id": user_id,
            **project_data
        }

        response = (
            supabase
            .table("projects")
            .insert(data_to_insert)
            .execute()
        )

        if not response.data:
            raise Exception("Insert returned no data")

        logger.info(f"Project created for user: {user_id}")
        return response.data[0]

    except Exception as e:
        logger.error(
            f"DB error creating project for {user_id}: {str(e)}"
        )
        raise


def get_all_projects(user_id: str) -> List[dict]:
    """
    Fetches all projects for a user.
    Ordered by created_at descending — most recently added first.

    Returns:
        List of dicts — empty list if none exist
    """
    try:
        response = (
            supabase
            .table("projects")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )

        logger.info(
            f"Fetched {len(response.data)} projects for user: {user_id}"
        )
        return response.data or []

    except Exception as e:
        logger.error(
            f"DB error fetching projects for {user_id}: {str(e)}"
        )
        raise


def get_project_by_id(
    project_id: str,
    user_id: str
) -> Optional[dict]:
    """
    Fetches a single project by its ID.
    Always filters by BOTH project_id AND user_id.

    Returns:
        dict — the project if found and belongs to user
        None — if not found or belongs to different user
    """
    try:
        response = (
            supabase
            .table("projects")
            .select("*")
            .eq("id", project_id)
            .eq("user_id", user_id)
            .single()
            .execute()
        )

        return response.data

    except Exception as e:
        error_message = str(e).lower()

        if "pgrst116" in error_message or "no rows" in error_message:
            logger.info(
                f"Project {project_id} not found for user: {user_id}"
            )
            return None

        logger.error(
            f"DB error fetching project {project_id}: {str(e)}"
        )
        raise


def update_project(
    project_id: str,
    user_id: str,
    update_data: dict
) -> Optional[dict]:
    """
    Updates fields of an existing project.
    Always filters by BOTH project_id AND user_id.

    Returns:
        dict — the updated project
        None — if not found or wrong user
    """
    try:
        response = (
            supabase
            .table("projects")
            .update(update_data)
            .eq("id", project_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            logger.warning(
                f"Update returned no data for project {project_id}"
            )
            return None

        logger.info(
            f"Project {project_id} updated for user: {user_id}"
        )
        return response.data[0]

    except Exception as e:
        logger.error(
            f"DB error updating project {project_id}: {str(e)}"
        )
        raise


def delete_project(project_id: str, user_id: str) -> bool:
    """
    Deletes a project row.
    Also cascades delete to all project_tasks
    (ON DELETE CASCADE in schema).
    Always filters by BOTH project_id AND user_id.

    Returns:
        True  — deletion successful
        False — not found or wrong user
    """
    try:
        response = (
            supabase
            .table("projects")
            .delete()
            .eq("id", project_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            logger.warning(
                f"Delete returned no data for project {project_id}"
            )
            return False

        logger.info(
            f"Project {project_id} deleted for user: {user_id}"
        )
        return True

    except Exception as e:
        logger.error(
            f"DB error deleting project {project_id}: {str(e)}"
        )
        raise


def update_project_progress(
    project_id: str,
    user_id: str,
    completion_percentage: int
) -> Optional[dict]:
    """
    Updates completion_percentage and auto-sets status:
      0%      → Planning
      1-99%   → In Progress
      100%    → Completed

    Note: 'On Hold' is never auto-set — it is always
    manually set by the student via PUT /projects/{id}.

    Returns:
        dict — updated project
        None — if not found
    """
    try:
        if completion_percentage == 0:
            new_status = "Planning"
        elif completion_percentage == 100:
            new_status = "Completed"
        else:
            new_status = "In Progress"

        response = (
            supabase
            .table("projects")
            .update({
                "completion_percentage": completion_percentage,
                "status": new_status
            })
            .eq("id", project_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            return None

        logger.info(
            f"Progress updated to {completion_percentage}% "
            f"for project {project_id}"
        )
        return response.data[0]

    except Exception as e:
        logger.error(
            f"DB error updating progress for project {project_id}: {str(e)}"
        )
        raise


def get_project_status_counts(user_id: str) -> dict:
    """
    Returns counts of projects by status for the summary
    in ProjectsListResponse.

    Returns:
        dict with planning_count, in_progress_count,
              completed_count, on_hold_count
    """
    try:
        response = (
            supabase
            .table("projects")
            .select("status")
            .eq("user_id", user_id)
            .execute()
        )

        projects = response.data or []

        planning = sum(
            1 for p in projects if p.get("status") == "Planning"
        )
        in_progress = sum(
            1 for p in projects if p.get("status") == "In Progress"
        )
        completed = sum(
            1 for p in projects if p.get("status") == "Completed"
        )
        on_hold = sum(
            1 for p in projects if p.get("status") == "On Hold"
        )

        return {
            "planning_count": planning,
            "in_progress_count": in_progress,
            "completed_count": completed,
            "on_hold_count": on_hold
        }

    except Exception as e:
        logger.error(
            f"DB error getting project status counts for {user_id}: {str(e)}"
        )
        raise