"""
Sapient OS — Study Tasks API Routes

Routes (all nested under /study-goals/{goal_id}/tasks):
  POST   /study-goals/{goal_id}/tasks/
  GET    /study-goals/{goal_id}/tasks/
  GET    /study-goals/{goal_id}/tasks/{task_id}
  PUT    /study-goals/{goal_id}/tasks/{task_id}
  DELETE /study-goals/{goal_id}/tasks/{task_id}
  PATCH  /study-goals/{goal_id}/tasks/{task_id}/complete

All routes are protected — valid JWT required.
The prefix "/study-goals" is applied in main.py.
"""

import logging
from fastapi import APIRouter, Depends, status

from app.schemas.study_tasks_schema import (
    CreateStudyTaskRequest,
    UpdateStudyTaskRequest,
    StudyTaskResponse,
    StudyTaskCreatedResponse,
    StudyTaskUpdatedResponse,
    StudyTaskDeletedResponse,
    StudyTasksListResponse
)
from app.controllers.study_tasks_controller import (
    handle_create_task,
    handle_get_all_tasks,
    handle_get_single_task,
    handle_update_task,
    handle_delete_task,
    handle_complete_task
)
from app.dependencies.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/{goal_id}/tasks/",
    response_model=StudyTaskCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a study task",
    description=(
        "Creates a new task under the specified study goal. "
        "task_name is required. "
        "Task deadline must not be after the goal exam date. "
        "Returns 404 if the goal does not exist or belongs to another user."
    )
)
def create_task(
    goal_id: str,
    request: CreateStudyTaskRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"POST /study-goals/{goal_id}/tasks/ "
        f"by user: {current_user['user_id']}"
    )
    return handle_create_task(goal_id, current_user["user_id"], request)


@router.get(
    "/{goal_id}/tasks/",
    response_model=StudyTasksListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get all tasks for a study goal",
    description=(
        "Returns all tasks under the specified study goal. "
        "Includes summary counts by status. "
        "Returns empty list if no tasks exist yet. "
        "Returns 404 if the goal does not exist."
    )
)
def get_all_tasks(
    goal_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"GET /study-goals/{goal_id}/tasks/ "
        f"by user: {current_user['user_id']}"
    )
    return handle_get_all_tasks(goal_id, current_user["user_id"])


@router.get(
    "/{goal_id}/tasks/{task_id}",
    response_model=StudyTaskResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a specific task",
    description=(
        "Returns a single task by its ID. "
        "Returns 404 if the task does not exist "
        "or does not belong to this goal."
    )
)
def get_task(
    goal_id: str,
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"GET /study-goals/{goal_id}/tasks/{task_id} "
        f"by user: {current_user['user_id']}"
    )
    return handle_get_single_task(task_id, goal_id, current_user["user_id"])


@router.put(
    "/{goal_id}/tasks/{task_id}",
    response_model=StudyTaskUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a study task",
    description=(
        "Updates an existing task. All fields optional. "
        "completed_hours cannot exceed estimated_hours. "
        "Status auto-updates based on completed_hours if not explicitly set."
    )
)
def update_task(
    goal_id: str,
    task_id: str,
    request: UpdateStudyTaskRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"PUT /study-goals/{goal_id}/tasks/{task_id} "
        f"by user: {current_user['user_id']}"
    )
    return handle_update_task(
        task_id, goal_id, current_user["user_id"], request
    )


@router.delete(
    "/{goal_id}/tasks/{task_id}",
    response_model=StudyTaskDeletedResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a study task",
    description=(
        "Permanently deletes a task. "
        "Returns 404 if task not found or belongs to different goal."
    )
)
def delete_task(
    goal_id: str,
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"DELETE /study-goals/{goal_id}/tasks/{task_id} "
        f"by user: {current_user['user_id']}"
    )
    return handle_delete_task(task_id, goal_id, current_user["user_id"])


@router.patch(
    "/{goal_id}/tasks/{task_id}/complete",
    response_model=StudyTaskUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Mark task as complete",
    description=(
        "Marks a task as Completed. "
        "Auto-sets completed_hours to estimated_hours "
        "if completed_hours is currently 0. "
        "Safe to call multiple times — idempotent."
    )
)
def complete_task(
    goal_id: str,
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"PATCH /study-goals/{goal_id}/tasks/{task_id}/complete "
        f"by user: {current_user['user_id']}"
    )
    return handle_complete_task(task_id, goal_id, current_user["user_id"])