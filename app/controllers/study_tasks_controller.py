"""
Sapient OS — Study Tasks Controller
Bridge between API layer and Study Tasks Service.
"""

import logging
from app.services.study_tasks_service import (
    create_new_task,
    get_all_tasks,
    get_single_task,
    update_existing_task,
    delete_existing_task,
    complete_task
)
from app.schemas.study_tasks_schema import (
    CreateStudyTaskRequest,
    UpdateStudyTaskRequest,
    StudyTaskResponse,
    StudyTaskCreatedResponse,
    StudyTaskUpdatedResponse,
    StudyTaskDeletedResponse,
    StudyTasksListResponse
)

logger = logging.getLogger(__name__)


def handle_create_task(
    goal_id: str,
    user_id: str,
    request: CreateStudyTaskRequest
) -> StudyTaskCreatedResponse:
    """Handles POST /study-goals/{goal_id}/tasks/"""
    task_data = request.model_dump()
    new_task = create_new_task(goal_id, user_id, task_data)
    return StudyTaskCreatedResponse(
        message="Study task created successfully",
        task=StudyTaskResponse(**new_task)
    )


def handle_get_all_tasks(
    goal_id: str,
    user_id: str
) -> StudyTasksListResponse:
    """Handles GET /study-goals/{goal_id}/tasks/"""
    result = get_all_tasks(goal_id, user_id)
    return StudyTasksListResponse(
        goal_id=result["goal_id"],
        total=result["total"],
        completed=result["completed"],
        in_progress=result["in_progress"],
        pending=result["pending"],
        tasks=[StudyTaskResponse(**t) for t in result["tasks"]]
    )


def handle_get_single_task(
    task_id: str,
    goal_id: str,
    user_id: str
) -> StudyTaskResponse:
    """Handles GET /study-goals/{goal_id}/tasks/{task_id}"""
    task = get_single_task(task_id, goal_id, user_id)
    return StudyTaskResponse(**task)


def handle_update_task(
    task_id: str,
    goal_id: str,
    user_id: str,
    request: UpdateStudyTaskRequest
) -> StudyTaskUpdatedResponse:
    """Handles PUT /study-goals/{goal_id}/tasks/{task_id}"""
    update_data = request.model_dump()
    updated_task = update_existing_task(task_id, goal_id, user_id, update_data)
    return StudyTaskUpdatedResponse(
        message="Study task updated successfully",
        task=StudyTaskResponse(**updated_task)
    )


def handle_delete_task(
    task_id: str,
    goal_id: str,
    user_id: str
) -> StudyTaskDeletedResponse:
    """Handles DELETE /study-goals/{goal_id}/tasks/{task_id}"""
    result = delete_existing_task(task_id, goal_id, user_id)
    return StudyTaskDeletedResponse(
        message=result["message"],
        id=result["id"]
    )


def handle_complete_task(
    task_id: str,
    goal_id: str,
    user_id: str
) -> StudyTaskUpdatedResponse:
    """Handles PATCH /study-goals/{goal_id}/tasks/{task_id}/complete"""
    completed_task = complete_task(task_id, goal_id, user_id)
    return StudyTaskUpdatedResponse(
        message="Task marked as completed",
        task=StudyTaskResponse(**completed_task)
    )