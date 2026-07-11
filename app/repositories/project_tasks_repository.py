"""
Sapient OS — Project Tasks Repository
Direct database operations for the project_tasks table.

Security pattern identical to study_tasks_repository:
  Every query filters by BOTH task ID AND project_id.
  This ensures a task can only be accessed
  through its parent project.

  The ownership chain is:
  auth.users → projects → project_tasks
  User must own the project to access its tasks.
"""

import logging
from typing import Optional, List
from app.database.supabase import supabase

logger = logging.getLogger(__name__)


def create_project_task(project_id: str, task_data: dict) -> dict:
    """
    Inserts a new project task under a specific project.

    Args:
        project_id — the parent project UUID
        task_data  — validated fields from CreateProjectTaskRequest

    Returns:
        dict — the newly created task row
    """
    try:
        data_to_insert = {
            "project_id": project_id,
            **task_data
        }

        response = (
            supabase
            .table("project_tasks")
            .insert(data_to_insert)
            .execute()
        )

        if not response.data:
            raise Exception("Insert returned no data")

        logger.info(f"Project task created for project: {project_id}")
        return response.data[0]

    except Exception as e:
        logger.error(
            f"DB error creating task for project {project_id}: {str(e)}"
        )
        raise


def get_all_project_tasks(project_id: str) -> List[dict]:
    try:
        response = (
            supabase
            .table("project_tasks")
            .select("*")
            .eq("project_id", project_id)
            .execute()
        )

        tasks = response.data or []

        def sort_key(task):
            d = task.get("deadline")
            return str(d) if d else "9999-99-99"

        tasks.sort(key=sort_key)

        logger.info(
            f"Fetched {len(tasks)} tasks for project: {project_id}"
        )
        return tasks

    except Exception as e:
        logger.error(
            f"DB error fetching tasks for project {project_id}: {str(e)}"
        )
        raise

def get_project_task_by_id(
    task_id: str,
    project_id: str
) -> Optional[dict]:
    """
    Fetches a single project task by its ID.

    IMPORTANT: Filters by BOTH task_id AND project_id.
    A task can only be fetched if it belongs to this project.

    Args:
        task_id    — the UUID of the task
        project_id — the UUID of the parent project

    Returns:
        dict — the task if found and belongs to this project
        None — if not found or belongs to different project
    """
    try:
        response = (
            supabase
            .table("project_tasks")
            .select("*")
            .eq("id", task_id)
            .eq("project_id", project_id)
            .single()
            .execute()
        )

        return response.data

    except Exception as e:
        error_message = str(e).lower()

        if "pgrst116" in error_message or "no rows" in error_message:
            logger.info(
                f"Project task {task_id} not found "
                f"for project: {project_id}"
            )
            return None

        logger.error(
            f"DB error fetching project task {task_id}: {str(e)}"
        )
        raise


def update_project_task(
    task_id: str,
    project_id: str,
    update_data: dict
) -> Optional[dict]:
    """
    Updates fields of an existing project task.
    Filters by BOTH task_id AND project_id.

    Returns:
        dict — the updated task
        None — if not found or belongs to different project
    """
    try:
        response = (
            supabase
            .table("project_tasks")
            .update(update_data)
            .eq("id", task_id)
            .eq("project_id", project_id)
            .execute()
        )

        if not response.data:
            logger.warning(
                f"Update returned no data for task {task_id}"
            )
            return None

        logger.info(
            f"Project task {task_id} updated for project: {project_id}"
        )
        return response.data[0]

    except Exception as e:
        logger.error(
            f"DB error updating project task {task_id}: {str(e)}"
        )
        raise


def delete_project_task(task_id: str, project_id: str) -> bool:
    """
    Deletes a single project task.
    Filters by BOTH task_id AND project_id.

    Returns:
        True  — deletion successful
        False — task not found or wrong project
    """
    try:
        response = (
            supabase
            .table("project_tasks")
            .delete()
            .eq("id", task_id)
            .eq("project_id", project_id)
            .execute()
        )

        if not response.data:
            logger.warning(
                f"Delete returned no data for task {task_id}"
            )
            return False

        logger.info(
            f"Project task {task_id} deleted from project: {project_id}"
        )
        return True

    except Exception as e:
        logger.error(
            f"DB error deleting project task {task_id}: {str(e)}"
        )
        raise


def mark_project_task_complete(
    task_id: str,
    project_id: str
) -> Optional[dict]:
    """
    Marks a project task as Completed.
    Simple status update — no hour calculation needed
    (unlike study tasks which have estimated/completed hours).

    Returns:
        dict — the updated task
        None — if not found
    """
    try:
        response = (
            supabase
            .table("project_tasks")
            .update({"status": "Completed"})
            .eq("id", task_id)
            .eq("project_id", project_id)
            .execute()
        )

        if not response.data:
            return None

        logger.info(f"Project task {task_id} marked complete")
        return response.data[0]

    except Exception as e:
        logger.error(
            f"DB error completing project task {task_id}: {str(e)}"
        )
        raise


def get_project_task_counts(project_id: str) -> dict:
    """
    Returns task counts by status for summary in list response.

    Returns:
        dict with total, completed, in_progress, pending
    """
    try:
        response = (
            supabase
            .table("project_tasks")
            .select("status")
            .eq("project_id", project_id)
            .execute()
        )

        tasks = response.data or []
        total = len(tasks)
        completed = sum(
            1 for t in tasks if t["status"] == "Completed"
        )
        in_progress = sum(
            1 for t in tasks if t["status"] == "In Progress"
        )
        pending = sum(
            1 for t in tasks if t["status"] == "Pending"
        )

        return {
            "total": total,
            "completed": completed,
            "in_progress": in_progress,
            "pending": pending
        }

    except Exception as e:
        logger.error(
            f"DB error getting task counts for project "
            f"{project_id}: {str(e)}"
        )
        raise