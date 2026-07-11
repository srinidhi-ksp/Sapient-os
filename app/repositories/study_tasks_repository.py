"""
Sapient OS — Study Tasks Repository
Direct database operations for the study_tasks table.

Critical security pattern used throughout this file:
  Every query filters by BOTH task ID AND study_goal_id.
  This ensures a task can only be accessed through its parent goal.

  Why this matters:
    If we only filter by task ID, a user could access any task
    by guessing its UUID. By also filtering by study_goal_id
    (which is verified to belong to the user in the service layer),
    we create a two-level ownership chain.

    auth.users → study_goals → study_tasks
    User must own the goal to access its tasks.
"""

import logging
from typing import Optional, List
from app.database.supabase import supabase

logger = logging.getLogger(__name__)


def create_task(goal_id: str, task_data: dict) -> dict:
    try:
        data_to_insert = {
            "study_goal_id": goal_id,
            **task_data
        }

        response = (
            supabase
            .table("study_tasks")
            .insert(data_to_insert)
            .execute()
        )

        if not response.data:
            raise Exception("Insert returned no data")

        logger.info(f"Task created for goal: {goal_id}")
        return response.data[0]

    except Exception as e:
        logger.error(f"DB error creating task for goal {goal_id}: {str(e)}")
        raise


def get_all_tasks_for_goal(goal_id: str) -> List[dict]:
    try:
        response = (
            supabase
            .table("study_tasks")
            .select("*")
            .eq("study_goal_id", goal_id)
            .execute()
        )

        tasks = response.data or []

        def sort_key(task):
            d = task.get("deadline")
            return str(d) if d else "9999-99-99"

        tasks.sort(key=sort_key)

        logger.info(
            f"Fetched {len(tasks)} tasks for goal: {goal_id}"
        )
        return tasks

    except Exception as e:
        logger.error(
            f"DB error fetching tasks for goal {goal_id}: {str(e)}"
        )
        raise

def get_task_by_id(task_id: str, goal_id: str) -> Optional[dict]:
    try:
        response = (
            supabase
            .table("study_tasks")
            .select("*")
            .eq("id", task_id)
            .eq("study_goal_id", goal_id)
            .single()
            .execute()
        )

        return response.data

    except Exception as e:
        error_message = str(e).lower()

        if "pgrst116" in error_message or "no rows" in error_message:
            logger.info(
                f"Task {task_id} not found for goal: {goal_id}"
            )
            return None

        logger.error(f"DB error fetching task {task_id}: {str(e)}")
        raise


def update_task(
    task_id: str,
    goal_id: str,
    update_data: dict
) -> Optional[dict]:
    try:
        response = (
            supabase
            .table("study_tasks")
            .update(update_data)
            .eq("id", task_id)
            .eq("study_goal_id", goal_id)
            .execute()
        )

        if not response.data:
            logger.warning(
                f"Update returned no data for task {task_id}"
            )
            return None

        logger.info(f"Task {task_id} updated for goal: {goal_id}")
        return response.data[0]

    except Exception as e:
        logger.error(f"DB error updating task {task_id}: {str(e)}")
        raise


def delete_task(task_id: str, goal_id: str) -> bool:
    try:
        response = (
            supabase
            .table("study_tasks")
            .delete()
            .eq("id", task_id)
            .eq("study_goal_id", goal_id)
            .execute()
        )

        if not response.data:
            logger.warning(
                f"Delete returned no data for task {task_id}"
            )
            return False

        logger.info(f"Task {task_id} deleted from goal: {goal_id}")
        return True

    except Exception as e:
        logger.error(f"DB error deleting task {task_id}: {str(e)}")
        raise


def mark_task_complete(task_id: str, goal_id: str) -> Optional[dict]:
    try:
        # First fetch the task to get estimated_hours
        task = get_task_by_id(task_id, goal_id)
        if task is None:
            return None

        # If completed_hours is 0 or None,
        # set it to estimated_hours when marking complete
        completed_hours = task.get("completed_hours", 0) or 0
        estimated_hours = task.get("estimated_hours")

        if completed_hours == 0 and estimated_hours:
            completed_hours = estimated_hours

        response = (
            supabase
            .table("study_tasks")
            .update({
                "status": "Completed",
                "completed_hours": completed_hours
            })
            .eq("id", task_id)
            .eq("study_goal_id", goal_id)
            .execute()
        )

        if not response.data:
            return None

        logger.info(f"Task {task_id} marked complete")
        return response.data[0]

    except Exception as e:
        logger.error(
            f"DB error marking task {task_id} complete: {str(e)}"
        )
        raise


def get_task_counts_for_goal(goal_id: str) -> dict:
    try:
        response = (
            supabase
            .table("study_tasks")
            .select("status")
            .eq("study_goal_id", goal_id)
            .execute()
        )

        tasks = response.data or []
        total = len(tasks)
        completed = sum(1 for t in tasks if t["status"] == "Completed")
        in_progress = sum(1 for t in tasks if t["status"] == "In Progress")
        pending = sum(1 for t in tasks if t["status"] == "Pending")

        return {
            "total": total,
            "completed": completed,
            "in_progress": in_progress,
            "pending": pending
        }

    except Exception as e:
        logger.error(
            f"DB error getting task counts for goal {goal_id}: {str(e)}"
        )
        raise