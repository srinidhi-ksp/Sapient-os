"""
Sapient OS — Project Tasks API Routes

Routes (all nested under /projects/{project_id}/tasks):
  POST   /projects/{project_id}/tasks/
  GET    /projects/{project_id}/tasks/
  GET    /projects/{project_id}/tasks/{task_id}
  PUT    /projects/{project_id}/tasks/{task_id}
  DELETE /projects/{project_id}/tasks/{task_id}
  PATCH  /projects/{project_id}/tasks/{task_id}/complete

All routes protected — valid JWT required.
The prefix "/projects" is applied in main.py.
"""

import logging
from fastapi import APIRouter, Depends, status

from app.schemas.project_tasks_schema import (
    CreateProjectTaskRequest,
    UpdateProjectTaskRequest,
    ProjectTaskResponse,
    ProjectTaskCreatedResponse,
    ProjectTaskUpdatedResponse,
    ProjectTaskDeletedResponse,
    ProjectTasksListResponse
)
from app.controllers.project_tasks_controller import (
    handle_create_project_task,
    handle_get_all_project_tasks,
    handle_get_single_project_task,
    handle_update_project_task,
    handle_delete_project_task,
    handle_complete_project_task
)
from app.dependencies.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/{project_id}/tasks/",
    response_model=ProjectTaskCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project task",
    description=(
        "Creates a new milestone task under the specified project. "
        "task_name is required. "
        "Task deadline must not be after the project deadline. "
        "Returns 404 if the project does not exist or belongs to another user."
    )
)
def create_project_task(
    project_id: str,
    request: CreateProjectTaskRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"POST /projects/{project_id}/tasks/ "
        f"by user: {current_user['user_id']}"
    )
    return handle_create_project_task(
        project_id, current_user["user_id"], request
    )


@router.get(
    "/{project_id}/tasks/",
    response_model=ProjectTasksListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get all tasks for a project",
    description=(
        "Returns all tasks for the specified project. "
        "Includes summary counts by status. "
        "Returns empty list if no tasks exist yet. "
        "Returns 404 if the project does not exist."
    )
)
def get_all_project_tasks(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"GET /projects/{project_id}/tasks/ "
        f"by user: {current_user['user_id']}"
    )
    return handle_get_all_project_tasks(
        project_id, current_user["user_id"]
    )


@router.get(
    "/{project_id}/tasks/{task_id}",
    response_model=ProjectTaskResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a specific project task",
    description=(
        "Returns one task by its ID. "
        "Returns 404 if the task does not exist "
        "or does not belong to this project."
    )
)
def get_project_task(
    project_id: str,
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"GET /projects/{project_id}/tasks/{task_id} "
        f"by user: {current_user['user_id']}"
    )
    return handle_get_single_project_task(
        task_id, project_id, current_user["user_id"]
    )


@router.put(
    "/{project_id}/tasks/{task_id}",
    response_model=ProjectTaskUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a project task",
    description=(
        "Updates an existing project task. All fields optional. "
        "Updated deadline must not exceed the project deadline. "
        "status can be manually set to In Progress via this endpoint."
    )
)
def update_project_task(
    project_id: str,
    task_id: str,
    request: UpdateProjectTaskRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"PUT /projects/{project_id}/tasks/{task_id} "
        f"by user: {current_user['user_id']}"
    )
    return handle_update_project_task(
        task_id, project_id, current_user["user_id"], request
    )


@router.delete(
    "/{project_id}/tasks/{task_id}",
    response_model=ProjectTaskDeletedResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a project task",
    description=(
        "Permanently deletes a project task. "
        "Returns 404 if task not found or belongs to different project."
    )
)
def delete_project_task(
    project_id: str,
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"DELETE /projects/{project_id}/tasks/{task_id} "
        f"by user: {current_user['user_id']}"
    )
    return handle_delete_project_task(
        task_id, project_id, current_user["user_id"]
    )


@router.patch(
    "/{project_id}/tasks/{task_id}/complete",
    response_model=ProjectTaskUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Mark project task as complete",
    description=(
        "Marks a project task as Completed. "
        "Safe to call multiple times — idempotent. "
        "Returns 404 if task not found or belongs to different project."
    )
)
def complete_project_task(
    project_id: str,
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"PATCH /projects/{project_id}/tasks/{task_id}/complete "
        f"by user: {current_user['user_id']}"
    )
    return handle_complete_project_task(
        task_id, project_id, current_user["user_id"]
    )