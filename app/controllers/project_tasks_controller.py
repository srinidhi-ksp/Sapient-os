"""
Sapient OS — Project Tasks Controller
Bridge between API layer and Project Tasks Service.
"""

import logging
from app.services.project_tasks_service import (
    create_new_project_task,
    get_all_tasks_for_project,
    get_single_project_task,
    update_existing_project_task,
    delete_existing_project_task,
    complete_project_task
)
from app.schemas.project_tasks_schema import (
    CreateProjectTaskRequest,
    UpdateProjectTaskRequest,
    ProjectTaskResponse,
    ProjectTaskCreatedResponse,
    ProjectTaskUpdatedResponse,
    ProjectTaskDeletedResponse,
    ProjectTasksListResponse
)

logger = logging.getLogger(__name__)


def handle_create_project_task(
    project_id: str,
    user_id: str,
    request: CreateProjectTaskRequest
) -> ProjectTaskCreatedResponse:
    """Handles POST /projects/{project_id}/tasks/"""
    task_data = request.model_dump()
    new_task = create_new_project_task(project_id, user_id, task_data)
    return ProjectTaskCreatedResponse(
        message="Project task created successfully",
        task=ProjectTaskResponse(**new_task)
    )


def handle_get_all_project_tasks(
    project_id: str,
    user_id: str
) -> ProjectTasksListResponse:
    """Handles GET /projects/{project_id}/tasks/"""
    result = get_all_tasks_for_project(project_id, user_id)
    return ProjectTasksListResponse(
        project_id=result["project_id"],
        total=result["total"],
        completed=result["completed"],
        in_progress=result["in_progress"],
        pending=result["pending"],
        tasks=[ProjectTaskResponse(**t) for t in result["tasks"]]
    )


def handle_get_single_project_task(
    task_id: str,
    project_id: str,
    user_id: str
) -> ProjectTaskResponse:
    """Handles GET /projects/{project_id}/tasks/{task_id}"""
    task = get_single_project_task(task_id, project_id, user_id)
    return ProjectTaskResponse(**task)


def handle_update_project_task(
    task_id: str,
    project_id: str,
    user_id: str,
    request: UpdateProjectTaskRequest
) -> ProjectTaskUpdatedResponse:
    """Handles PUT /projects/{project_id}/tasks/{task_id}"""
    update_data = request.model_dump()
    updated_task = update_existing_project_task(
        task_id, project_id, user_id, update_data
    )
    return ProjectTaskUpdatedResponse(
        message="Project task updated successfully",
        task=ProjectTaskResponse(**updated_task)
    )


def handle_delete_project_task(
    task_id: str,
    project_id: str,
    user_id: str
) -> ProjectTaskDeletedResponse:
    """Handles DELETE /projects/{project_id}/tasks/{task_id}"""
    result = delete_existing_project_task(task_id, project_id, user_id)
    return ProjectTaskDeletedResponse(
        message=result["message"],
        id=result["id"]
    )


def handle_complete_project_task(
    task_id: str,
    project_id: str,
    user_id: str
) -> ProjectTaskUpdatedResponse:
    """Handles PATCH /projects/{project_id}/tasks/{task_id}/complete"""
    completed_task = complete_project_task(task_id, project_id, user_id)
    return ProjectTaskUpdatedResponse(
        message="Project task marked as completed",
        task=ProjectTaskResponse(**completed_task)
    )
