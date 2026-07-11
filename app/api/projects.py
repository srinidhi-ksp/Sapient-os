"""
Sapient OS — Projects API Routes
Defines all /projects/* endpoints.

Routes:
  POST   /projects/                     Create a new project
  GET    /projects/                     Get all projects with summary
  GET    /projects/{project_id}         Get one project
  PUT    /projects/{project_id}         Update a project
  DELETE /projects/{project_id}         Delete a project
  PATCH  /projects/{project_id}/progress  Update completion percentage

All routes protected — valid JWT required.
Prefix "/projects" applied in main.py.
"""

import logging
from fastapi import APIRouter, Depends, status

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
from app.controllers.projects_controller import (
    handle_create_project,
    handle_get_all_projects,
    handle_get_project,
    handle_update_project,
    handle_delete_project,
    handle_update_progress
)
from app.dependencies.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/",
    response_model=ProjectCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
    description=(
        "Creates a new project in the student's portfolio. "
        "project_title is the only required field. "
        "deadline, if provided, must be a future date. "
        "github_url, if provided, must start with http:// or https://"
    )
)
def create_project(
    request: CreateProjectRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(f"POST /projects/ by user: {current_user['user_id']}")
    return handle_create_project(current_user["user_id"], request)


@router.get(
    "/",
    response_model=ProjectsListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get all projects",
    description=(
        "Returns all projects for the authenticated student, "
        "most recently added first. "
        "Includes a status breakdown summary. "
        "Returns empty list if no projects exist."
    )
)
def get_all_projects(
    current_user: dict = Depends(get_current_user)
):
    logger.info(f"GET /projects/ by user: {current_user['user_id']}")
    return handle_get_all_projects(current_user["user_id"])


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a specific project",
    description=(
        "Returns one project by its ID. "
        "Returns 404 if not found or belongs to a different user."
    )
)
def get_project(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"GET /projects/{project_id} by user: {current_user['user_id']}"
    )
    return handle_get_project(project_id, current_user["user_id"])


@router.put(
    "/{project_id}",
    response_model=ProjectUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a project",
    description=(
        "Updates an existing project. All fields optional. "
        "Send only the fields you want to change. "
        "status can be manually set to On Hold via this endpoint."
    )
)
def update_project(
    project_id: str,
    request: UpdateProjectRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"PUT /projects/{project_id} by user: {current_user['user_id']}"
    )
    return handle_update_project(
        project_id, current_user["user_id"], request
    )


@router.delete(
    "/{project_id}",
    response_model=ProjectDeletedResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a project",
    description=(
        "Permanently deletes a project and all its project tasks. "
        "This action cannot be undone. "
        "Returns 404 if not found or belongs to different user."
    )
)
def delete_project(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"DELETE /projects/{project_id} by user: {current_user['user_id']}"
    )
    return handle_delete_project(project_id, current_user["user_id"])


@router.patch(
    "/{project_id}/progress",
    response_model=ProjectUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Update project completion percentage",
    description=(
        "Updates the completion percentage. "
        "Status is automatically updated: "
        "0% = Planning, 1-99% = In Progress, 100% = Completed. "
        "On Hold status is never auto-set — use PUT to set it manually."
    )
)
def update_progress(
    project_id: str,
    request: UpdateProjectProgressRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"PATCH /projects/{project_id}/progress "
        f"by user: {current_user['user_id']}"
    )
    return handle_update_progress(
        project_id, current_user["user_id"], request
    )