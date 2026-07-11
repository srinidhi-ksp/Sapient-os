"""
Sapient OS — Study Goals API Routes
Defines all /study-goals/* endpoints.

Routes:
  POST   /study-goals/                   Create a new study goal
  GET    /study-goals/                   Get all study goals
  GET    /study-goals/{goal_id}          Get one study goal
  PUT    /study-goals/{goal_id}          Update a study goal
  DELETE /study-goals/{goal_id}          Delete a study goal
  PATCH  /study-goals/{goal_id}/progress Update progress only

All routes are protected — valid JWT required.
The prefix "/study-goals" is applied in main.py.
"""

import logging
from fastapi import APIRouter, Depends, status

from app.schemas.study_goals_schema import (
    CreateStudyGoalRequest,
    UpdateStudyGoalRequest,
    UpdateProgressRequest,
    StudyGoalResponse,
    StudyGoalCreatedResponse,
    StudyGoalUpdatedResponse,
    StudyGoalDeletedResponse,
    StudyGoalsListResponse
)
from app.controllers.study_goals_controller import (
    handle_create_study_goal,
    handle_get_all_study_goals,
    handle_get_study_goal,
    handle_update_study_goal,
    handle_delete_study_goal,
    handle_update_progress
)
from app.dependencies.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/",
    response_model=StudyGoalCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new study goal",
    description=(
        "Creates a new study goal for the authenticated student. "
        "subject, exam_name, and exam_date are required. "
        "exam_date must be a future date."
    )
)
def create_study_goal(
    request: CreateStudyGoalRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(f"POST /study-goals/ by user: {current_user['user_id']}")
    return handle_create_study_goal(current_user["user_id"], request)


@router.get(
    "/",
    response_model=StudyGoalsListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get all study goals",
    description=(
        "Returns all study goals for the authenticated student. "
        "Ordered by nearest exam date first. "
        "Returns empty list if no goals exist."
    )
)
def get_all_study_goals(
    current_user: dict = Depends(get_current_user)
):
    logger.info(f"GET /study-goals/ by user: {current_user['user_id']}")
    return handle_get_all_study_goals(current_user["user_id"])


@router.get(
    "/{goal_id}",
    response_model=StudyGoalResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a specific study goal",
    description=(
        "Returns one study goal by its ID. "
        "Returns 404 if the goal does not exist "
        "or belongs to a different user."
    )
)
def get_study_goal(
    goal_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"GET /study-goals/{goal_id} by user: {current_user['user_id']}"
    )
    return handle_get_study_goal(goal_id, current_user["user_id"])


@router.put(
    "/{goal_id}",
    response_model=StudyGoalUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a study goal",
    description=(
        "Updates an existing study goal. "
        "All fields are optional — send only what you want to change. "
        "Returns 404 if goal not found or belongs to different user."
    )
)
def update_study_goal(
    goal_id: str,
    request: UpdateStudyGoalRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"PUT /study-goals/{goal_id} by user: {current_user['user_id']}"
    )
    return handle_update_study_goal(goal_id, current_user["user_id"], request)


@router.delete(
    "/{goal_id}",
    response_model=StudyGoalDeletedResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a study goal",
    description=(
        "Deletes a study goal and all its associated study tasks. "
        "This action is permanent and cannot be undone. "
        "Returns 404 if goal not found or belongs to different user."
    )
)
def delete_study_goal(
    goal_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"DELETE /study-goals/{goal_id} by user: {current_user['user_id']}"
    )
    return handle_delete_study_goal(goal_id, current_user["user_id"])


@router.patch(
    "/{goal_id}/progress",
    response_model=StudyGoalUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Update study goal progress",
    description=(
        "Updates the completion percentage of a study goal. "
        "Status is automatically updated based on progress: "
        "0% = Pending, 1-99% = In Progress, 100% = Completed."
    )
)
def update_progress(
    goal_id: str,
    request: UpdateProgressRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"PATCH /study-goals/{goal_id}/progress "
        f"by user: {current_user['user_id']}"
    )
    return handle_update_progress(goal_id, current_user["user_id"], request)