"""
Sapient OS — Projects Controller
Bridge between API layer and Projects Service.
"""

import logging
from app.services.projects_service import (
    create_new_project,
    get_all_projects_for_user,
    get_single_project,
    update_existing_project,
    delete_existing_project,
    update_project_completion
)
from app.schemas.projects_schema import (
    CreateProjectRequest,
    UpdateProjectRequest,
    UpdateProjectProgressRequest,
    ProjectResponse,
    ProjectCreatedResponse,
    ProjectUpdatedResponse,
    ProjectDeletedResponse,
    ProjectsListResponse
)

logger = logging.getLogger(__name__)


def handle_create_project(
    user_id: str,
    request: CreateProjectRequest
) -> ProjectCreatedResponse:
    """Handles POST /projects/"""
    project_data = request.model_dump()
    new_project = create_new_project(user_id, project_data)
    return ProjectCreatedResponse(
        message="Project created successfully",
        project=ProjectResponse(**new_project)
    )


def handle_get_all_projects(user_id: str) -> ProjectsListResponse:
    """Handles GET /projects/"""
    result = get_all_projects_for_user(user_id)
    return ProjectsListResponse(
        total=result["total"],
        planning_count=result["planning_count"],
        in_progress_count=result["in_progress_count"],
        completed_count=result["completed_count"],
        on_hold_count=result["on_hold_count"],
        projects=[ProjectResponse(**p) for p in result["projects"]]
    )


def handle_get_project(
    project_id: str,
    user_id: str
) -> ProjectResponse:
    """Handles GET /projects/{id}"""
    project = get_single_project(project_id, user_id)
    return ProjectResponse(**project)


def handle_update_project(
    project_id: str,
    user_id: str,
    request: UpdateProjectRequest
) -> ProjectUpdatedResponse:
    """Handles PUT /projects/{id}"""
    update_data = request.model_dump()
    updated_project = update_existing_project(project_id, user_id, update_data)
    return ProjectUpdatedResponse(
        message="Project updated successfully",
        project=ProjectResponse(**updated_project)
    )


def handle_delete_project(
    project_id: str,
    user_id: str
) -> ProjectDeletedResponse:
    """Handles DELETE /projects/{id}"""
    result = delete_existing_project(project_id, user_id)
    return ProjectDeletedResponse(
        message=result["message"],
        id=result["id"]
    )


def handle_update_progress(
    project_id: str,
    user_id: str,
    request: UpdateProjectProgressRequest
) -> ProjectUpdatedResponse:
    """Handles PATCH /projects/{id}/progress"""
    updated_project = update_project_completion(
        project_id,
        user_id,
        request.completion_percentage
    )
    return ProjectUpdatedResponse(
        message=f"Progress updated to {request.completion_percentage}%",
        project=ProjectResponse(**updated_project)
    )